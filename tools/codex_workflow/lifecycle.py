"""Cross-record constraints applied to both installed and projected reports."""
import gates
import inputs
import proof
import recovery
import state
from workflow_records import field, require
from gates import utc, paths


def assignments(plan, scope, report, data, reg, completed):
    """Use original authorizations and immutable return records, including measured deltas."""
    rows = gates.read_rows(report, "Assignments")
    bindings, bases = {}, {}
    manifest = state.manifest(plan, scope)
    for key, role, actor, phase, cid, acs, owned, changed, status, source in rows:
        t, r = reg.tickets.get(key), reg.returns.get(key)
        require(t and r and t["scope"] == scope and t["plan"] == plan.fingerprint
                and t["checks"] == sorted(plan.evidence[scope]) and t["role"] == role and
                t["phase"] == phase and t["actor"] == actor and t["owned"] == owned and
                t["acs"] == sorted(acs.split(",")) and r["candidate"] == cid and r["changed"] == changed
                and r["chain"] == data["chain"] and r["record"] == data["verdicts"][key][1]
                and utc(r["utc"]) <= completed, "Missing or conflicting assignment return " + key)
        require(reg.last[key.rsplit(".", 1)[0]] == key, "Superseded assignment " + key)
        bindings[source] = t, r
        if phase == "build":
            repo = t["repo"]
            require(repo in manifest["roots"], "Repository outside current manifest")
            require(bases.setdefault(repo, t["snapshot"]) == t["snapshot"],
                    "Use one common measured base per repository")

    # Rows prove which receipts were submitted. The journal determines which
    # baselines and changes must be accounted for, even for an omitted root.
    submitted = {row[0] for row in rows}
    deltas, errors = {}, []
    for r in reg.history.get(scope, ()):
        if (r["op"] != "return" or r["plan"] != plan.fingerprint or
                r["candidate"] != data["candidate"] or r["chain"] != data["chain"]):
            continue
        key = r["id"]
        t = reg.tickets[key]
        if t["phase"] != "build":
            continue
        repo = t["repo"]
        require(repo in manifest["roots"], "Repository outside current manifest " + repo)
        latest = reg.last[key.rsplit(".", 1)[0]]
        if key != latest:
            successor = reg.returns.get(latest)
            if successor and (successor["candidate"], successor["chain"]) != (data["candidate"], data["chain"]):
                continue
        # A same-candidate retest may close on a later baseline. Retain the
        # earlier measurement, but require only the latest receipt in its line.
        expected = deltas.setdefault((repo, t["snapshot"]), set())
        if r["changed"] != "-":
            expected.update(paths(r["changed"]))
            if latest not in submitted:
                errors.append(f"Missing current writer {latest} in {repo} (change {key})")

    for (repo, snapshot), expected in deltas.items():
        before = proof.read(plan.docs, snapshot)
        root = inputs.inside(plan.docs.resolve().parent, manifest["roots"][repo])
        cache = plan.scan
        after = (cache.files[root] if cache is not None and root in cache.files
                 else state.tree(plan, manifest["roots"][repo]))
        difference = state.changed(before, after) ^ expected
        if difference:
            errors.append("Unassigned or missing actual diff in " + repo + " / " +
                          ", ".join(sorted(difference)[:8]))
    require(not errors, " / ".join(errors))
    return bindings


def validate(plan, scope, report, results, index):
    reg, data = plan.registry, plan.proof[scope]
    completed = utc(field(report, "Completed"))
    parents = [results[s] for s in plan.deps[scope]]
    constraints = [r.cleared for r in parents]
    invalid = index.invalidated.get(scope)
    if not invalid and not any(r[2] in gates.RETURNED for r in index.events.get(scope, [])):
        require(data["after"] == "-", "Unexpected retest link")
    if invalid:
        barrier = utc(invalid[4])
        if completed > barrier:
            constraints.append(barrier)
            require(data["after"] == inputs.digest(invalid), "Missing link to archived feedback")
        else:
            require(index.events.get(scope, [])[-1:] == [invalid], "Evidence predates invalidation")
    receipts = assignments(plan, scope, report, data, reg, completed)
    jobs = gates.read_rows(report, "Jobs")
    runs = data["runs"].values()
    for barrier in constraints:
        require(all(utc(run["started"]) > barrier for run in runs),
                "Run must start after prerequisites and invalidation")
        require(all(utc(start) > barrier for start in data["starts"].values()),
                "CI must start after prerequisites and invalidation")
    automation = [utc(r["finished"]) for r in runs]
    if scope == "release" or scope in plan.blocking:
        automation.extend(utc(r[2]) for r in jobs if r[2] != "-")
    review_floor = max(automation + constraints)
    if scope == "release":
        survey = plan.surveys[scope]
        require(survey > max([review_floor] + [r.ci_at for r in parents if r.ci_at]),
                "Release QA must follow prerequisites and required automation")
        review_floor = survey
    for t, r in receipts.values():
        if t["phase"] == "verify":
            require(utc(r["utc"]) > review_floor and all(utc(t["utc"]) > c for c in constraints),
                    "Reviewer outside verification cycle " + t["id"])
            if scope == "release" and t["role"] == "qa":
                require(utc(t["utc"]) <= plan.surveys[scope], "QA survey predates dispatch")
    for issue, severity, _, fix, test in gates.read_rows(report, "Findings"):
        item = reg.issues.get(issue)
        writer, fixed = receipts[fix]
        tester, tested = receipts[test]
        require(item and item.get("origin") and item["severity"] == severity and
                item["scope"] == scope and reg.repairs.get(issue) == writer["id"]
                and writer["issue"] == issue and item["ac"] in tester["acs"],
                "Unlinked issue, repair or retest " + issue)
        action = writer["work"]
        floor = utc(fixed["utc"]) if scope != "release" else utc(writer["utc"])
        if action == "LINK":
            # Release confirmation points to the current, already-cleared slice fix.
            matches = [(s, row) for s in plan.order for row in
                       gates.read_rows(index.reports[s], "Findings") if row[0] == writer["reason"].split()[0]]
            require(len(matches) == 1 and matches[0][1][2] == "RESOLVED" and
                    item["ac"] in plan.evidence[matches[0][0]], "Unknown slice resolution")
            linked = reg.repairs.get(matches[0][1][0])
            require(linked and reg.issues[matches[0][1][0]]["ac"] == item["ac"] and reg.returns[linked]["changed"] != "-" and
                    utc(reg.returns[linked]["utc"]) > utc(item["utc"]), "Missing linked slice change")
            floor = max(floor, utc(reg.returns[linked]["utc"]))
        elif action == "NO_CHANGE":
            require(fixed["changed"] == "-" and writer["reason"].strip(), "Explain no-change outcome")
        else:
            require(action in recovery.ATTEMPTS and fixed["changed"] != "-", "Missing repair delta")
        times = [utc(item["utc"])] + index.opened.get((scope, issue), [])
        require(utc(writer["utc"]) > max(times) and utc(fixed["utc"]) >= utc(writer["utc"])
                and all(utc(r["started"]) > floor for r in runs)
                and all(utc(start) > floor for start in data["starts"].values())
                and utc(tested["utc"]) > utc(fixed["utc"])
                and utc(tested["utc"]) > max(utc(r["finished"]) for r in runs)
                and tested["actor"].casefold() != fixed["actor"].casefold(),
                "Need fresh independent retest after issue and fix " + issue)
