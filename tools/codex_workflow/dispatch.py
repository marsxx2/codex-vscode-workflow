"""Create local authorizations, reconcile returns and inspect grouping candidates."""
import argparse
from collections import defaultdict
import json
import sys
from uuid import uuid4

import check
import gates
import inputs
import state
import proof
import recovery
from workflow_records import require, table, names


def groups(plan):
    """Only explicit, equivalent, ungated leaf declarations. Never edit the plan."""
    buckets = defaultdict(list)
    used = set().union(*(plan.deps[s] for s in plan.order))
    seen = set()
    text = inputs.inside(plan.docs, "plan.md").read_text(encoding="utf-8-sig")
    for scope, *conditions in table(text, "Grouping", "Slice Outcome Owner Paths Environment Rollback"):
        require(scope in plan.order and scope not in seen, "Unknown or duplicate grouping scope")
        seen.add(scope)
        require(all(inputs.pin(x) for x in conditions), "Explicit grouping pins required")
        if (scope in used or scope in plan.gates or plan.risks[scope] != "LOW"
                or plan.flags[scope] or scope == "S-00"):
            continue
        key = (tuple(conditions), tuple(sorted(plan.deps[scope])),
               tuple(sorted(plan.arch.targets[scope])),
               tuple(sorted(k for k in plan.evidence[scope] if not k.startswith("AC-"))))
        buckets[key].append(scope)
    return [{"review": members, "keep": sorted(k for s in members for k in plan.evidence[s]
                                              if k.startswith("AC-"))}
            for members in buckets.values() if len(members) > 1]


def effort(plan, scope, role, action):
    high = (plan.risks.get(scope) == "HIGH" or "complex" in plan.flags.get(scope, set())
            or action == "REDESIGN")
    return "high" if role == "implementer" and high else "configured"


def projection(t):
    result = dict(ID=t["id"], Role=t["role"], Scope=t["scope"], Base=t["base"], Lease=t["lease"],
                  Stop="drift, conflict, blocked or incomplete evidence")
    if (t["scope"], t["role"]) == ("release", "qa"):
        return dict(result, First="Inventory only from original overview and approved changes. Return before mapping.")
    return dict(result, Owned=t["owned"], ACs=t["acs"], Plan=t["plan"], Repo=t["repo"],
                Action=t["work"], Effort=t["effort"], Issue=t["issue"])


def authorization(reg, scope, role, base, lease, owned="-", attempt=None, actor=None, repo=None,
                  root=None, action="INITIAL", issue="-", reason="", criteria=None, stamp=None):
    plan = reg.plan
    require(scope in plan.evidence and inputs.pin(base) and inputs.pin(lease), "Pin scope, base and lease")
    allowed = gates.roles(plan, scope)
    if scope != "release" and "platform" in plan.flags[scope]:
        if plan.platform != "OFF":
            allowed.add("platform_engineer")
        allowed.add("implementer")
    require(role in allowed, "Role is outside this build or review")
    reviewer = role in gates.REVIEW.values()
    identity = attempt or f"A-{scope}-{uuid4().hex}.1"
    gates.attempt(scope, identity)
    aliases = plan.arch.template(scope)["roots"]
    repo = repo or (next(iter(aliases)) if len(aliases) == 1 else None)
    if reviewer:
        plan.expected(scope, base)
        require(owned == "-" and not root, "Reviewer must be read only")
        repo, snapshot = "-", "-"
    else:
        require(repo in aliases, "Specify an authorized repository")
        paths = gates.paths(owned)
        require(len(paths) == len({s.casefold() for s in paths}), "Overlapping paths")
        root = root or "."
        snapshot = proof.seal(plan.docs, state.tree(plan, root))
    acs = {k for k in plan.evidence[scope] if k.startswith("AC-")}
    requested = names(criteria) if criteria else acs
    require(requested and requested <= acs and (not reviewer or requested == acs),
            "Invalid assignment criteria")
    require(all(k in plan.commands for k in gates.test_keys(plan.evidence[scope])),
            "Pin each required test target before dispatch")
    require("|" not in owned and "\n" not in owned and "\r" not in owned, "Invalid ownership cell")
    require(actor and actor.casefold() not in {k.casefold() for k in plan.testers}, "Pin a distinct thread alias")
    work = action
    if action in {"REPLACE", "RESUME"}:
        prior = reg.last.get(identity.rsplit(".", 1)[0])
        require(prior, "Unknown interrupted assignment")
        work = reg.tickets[prior]["work"]
        reason = reg.tickets[prior]["reason"]
    return dict(op="dispatch", id=identity, role=role, scope=scope, base=base, lease=lease,
                phase="verify" if reviewer else "build", plan=plan.fingerprint, acs=sorted(requested),
                checks=sorted(plan.evidence[scope]), repo=repo, owned=owned, actor=actor,
                root=root or "-", snapshot=snapshot, action=action, work=work, issue=issue,
                reason=reason, utc=stamp or state.now(), effort=effort(plan, scope, role, work))


def ticket(plan, *args, **kw):
    reg = state.Registry(plan)
    t = authorization(reg, *args, **kw)
    reg.commit(t)
    return projection(t)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("groups", "inspect", "migrate", "resume-journal"):
        sub.add_parser(cmd)
    t = sub.add_parser("ticket")
    for key in ("scope", "role", "base", "lease"):
        t.add_argument(key)
    t.add_argument("--actor", required=True)
    for key in ("owned", "attempt", "repo", "root", "action", "issue", "reason", "criteria"):
        t.add_argument("--" + key, default=argparse.SUPPRESS)
    for cmd, fields in (("close", "key cid record actor base repo lease declared"),
                        ("rows", "scope cid"), ("fail", "id issue record"), ("interrupt", "id action record"), ("triage", "scope issue ac cause origin"),
                        ("reconcile", "scope issue record"), ("remember", "scope")):
        p = sub.add_parser(cmd)
        for field in fields.split():
            p.add_argument(field)
    args = vars(parser.parse_args())
    cmd = args.pop("cmd")
    try:
        plan = check.Plan(check.DEFAULT_DOCS)
        reg = state.Registry(plan, resume=cmd == "resume-journal")
        scope = args.get("scope")
        require(not scope or scope in plan.evidence, "Unknown scope")
        if cmd not in {"groups", "inspect", "migrate"}:
            reg.check_legacy()
        if cmd == "groups":
            result = groups(plan)
        elif cmd == "migrate":
            require(not reg.sequence, "Already initialized")
            rows = [r for entries in recovery.read(plan)[1].values() for r in entries]
            reg.commit(dict(op="init", carry=rows, legacy=inputs.digest(rows)))
            result = reg.imported
        elif cmd == "ticket":
            index = check.ledger.index(plan)
            require(scope not in index.holds and not index.errors.get(scope),
                    "Reconcile active requests or identity conflicts before dispatch")
            results = check.evaluate(plan, plan.docs, scope, index)
            require(all(results[s].usable for s in plan.deps[scope]), "Blocked dependency")
            require(not any(reg.imported[i][0] == scope and action != "RESOLVED"
                            for i, action in reg.debts.items()), "Reconcile migration")
            result = ticket(plan, **args)
        elif cmd == "rows":
            plan.expected(scope, args["cid"])
            result = []
            for key, event in reg.returns.items():
                t = reg.tickets[key]
                if (t["scope"] == scope and t["plan"] == plan.fingerprint and event["candidate"] == args["cid"]
                        and reg.last[key.rsplit(".", 1)[0]] == key):
                    row = [key, t["role"], t["actor"], t["phase"], event["candidate"],
                           ",".join(t["acs"]), t["owned"], event["changed"], "BLOCKED", event["record"]]
                    result.append(dict(zip(gates.HEADERS["Assignments"].split(), row)))
        elif cmd == "close":
            event = reg.record(**args)
            reg.commit(event)
            result = event
        elif cmd == "fail":
            require(args["id"] in reg.open, "Unknown assignment")
            event = dict(op=cmd, scope=reg.open[args["id"]]["scope"], utc=state.now(), **args)
            reg.commit(event)
            result = event
        elif cmd == "interrupt":
            require(args["id"] in reg.open and args["action"] in {"WAIT","STOPPED","BLOCKED","UNBLOCK"},
                    "Unknown interruption or assignment")
            event = dict(op=args.pop("action"), scope=reg.open[args["id"]]["scope"], utc=state.now(), **args)
            reg.commit(event)
            result = event
        elif cmd in {"triage", "reconcile"}:
            reg.commit(dict(op=cmd, utc=state.now(), **args))
            result = reg.issues.get(args["issue"], reg.tip)
        elif cmd == "remember":
            text = inputs.inside(plan.docs, "reports/" + scope + ".md").read_text(encoding="utf-8-sig")
            require(check.field(text, "Scope") == scope, "Check decision scope")
            reg.remember(text)
            result = reg.tip
        else:
            result = dict(head=reg.tip, open=reg.open, stops=reg.wait, issues=reg.issues, attempts=reg.count,
                          legacy=reg.debts, failures=reg.failures, decisions=list(reg.decisions.values()), returns=reg.returns)
        print(json.dumps(result, separators=(",", ":")))
        return 0
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        print("HOLD /", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
