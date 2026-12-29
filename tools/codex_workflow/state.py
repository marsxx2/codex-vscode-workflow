"""Coordinator-owned authorization journal. No agents, network, or product writes."""
from collections import defaultdict
from datetime import datetime, timezone
import json
import os
import tempfile

import inputs
import gates
import proof
import recovery
from inputs import digest, inside, pin
from workflow_records import require, field

REPAIRS = recovery.ATTEMPTS
RETRY = {"REPLACE", "RESUME", "RETEST", *REPAIRS, "NO_CHANGE", "LINK"}
REVIEW = set(gates.REVIEW.values())


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=inputs.unique_object)


def manifest(plan, scope):
    return load(inside(plan.docs, f"candidates/{scope}.json"))


def tree(plan, location):
    return inputs.inventory(inside(plan.docs.resolve().parent, location), details=True)


def changed(before, after):
    return {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}


def conflict(a, b):
    a, b = a.casefold(), b.casefold()
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def head(folder, key):
    with tempfile.NamedTemporaryFile(dir=folder, delete=False, mode="w", encoding="ascii") as tmp:
        tmp.write(key + "\n")
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, folder / "HEAD")
    if os.name == "posix":
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


class Registry:
    """One immutable transaction per file. Replay only, never trust a derived status."""
    def __init__(self, plan, resume=False):
        self.plan = plan
        self.folder = inside(plan.docs, "state")
        self.sequence, self.tip = 0, "-"
        self.tickets, self.returns, self.last, self.open = {}, {}, {}, {}
        self.wait, self.stops, self.refs, self.replaced = {}, defaultdict(int), set(), set()
        self.failures = {}
        self.people = {}
        self.issues, self.causes, self.count, self.repairs = {}, {}, defaultdict(int), {}
        self.decisions, self.history = {}, defaultdict(list)
        self.legacy, self.imported, self.debts = None, {}, {}
        if not self.folder.exists():
            require(not resume, "Missing journal")
            return
        require(self.folder.is_dir(), "Invalid journal")
        entries = sorted(self.folder.iterdir())
        pointer = inside(self.folder, "HEAD")
        previous = "-"
        for file in entries:
            require(not file.is_symlink() and file.is_file(), "Unexpected journal link or directory")
            if file == pointer:
                continue
            require(file.name == f"{self.sequence+1:09d}.json", "Journal gap or partial transaction " + file.name)
            # A validated fixed filename and non-link parent need no repeated path resolution.
            require(not getattr(file.lstat(), "st_file_attributes", 0) & 0x400, "Reparse point in journal")
            doc = load(file)
            proof.object_keys(doc, ["previous", "events", "key"], "journal entry")
            batch = doc["events"]
            require(doc["previous"] == self.tip and type(batch) is list and batch
                    and doc["key"] == digest([self.tip, batch]), "Broken journal chain")
            for event in batch:
                self.apply(event)
            self.sequence += 1
            previous, self.tip = self.tip, doc["key"]
        saved = pointer.read_text("ascii").strip() if pointer.exists() else "-"
        require(self.sequence and self.legacy is not None, "Missing journal genesis")
        if resume and saved == previous and saved != self.tip:
            head(self.folder, self.tip)
        else:
            require(saved == self.tip, "Interrupted journal or missing tail. Inspect backup before resume")

    def commit(self, *events):
        """Validate before publishing. Concurrent issuers contend for one create-only slot."""
        if self.sequence:
            self.check_legacy()
        if not self.sequence and events[0]["op"] != "init":
            rows = recovery.read(self.plan)[1]
            require(not any(rows.values()), "Migrate legacy recovery first")
            events = (dict(op="init", legacy=digest([]), carry=[]),) + events
        for event in events:
            self.apply(event)
        key = digest([self.tip, events])
        data = dict(previous=self.tip, events=events, key=key)
        self.folder.mkdir(exist_ok=True)
        slot = self.folder / f"{self.sequence+1:09d}.json"
        require(not slot.exists() and not slot.is_symlink(), "Concurrent dispatch. Reload state")
        proof.publish(slot, json.dumps(data, sort_keys=True, allow_nan=False) + "\n")
        head(self.folder, key)
        self.tip, self.sequence = key, self.sequence + 1

    def apply(self, event):
        require(type(event) is dict and isinstance(event.get("op"), str), "Invalid event")
        op = event["op"]
        if op == "init":
            require(self.legacy is None, "Duplicated initialization")
            self.legacy = event["legacy"]
            for row in event["carry"]:
                scope, ac, issue, cause, original, candidate, action, source = row
                key = scope, ac, recovery.stable(cause)
                require(self.causes.setdefault(key, issue) == issue, "Legacy identity mismatch")
                self.imported[issue] = row
                self.count[issue] += int(action in REPAIRS)
                self.refs.add(source.casefold())
                self.debts[issue] = action
            require(self.legacy == digest(event["carry"]), "Incorrect migration digest")
            return
        require(self.legacy is not None, "Missing initialization")
        scope = event["scope"]
        at = gates.utc(event["utc"])
        self.history[scope].append(event)
        if op == "decision":
            rows = event["rows"]
            prior = self.decisions.get((scope, event["candidate"]), [])
            require(rows and rows[:len(prior)] == prior and len(rows) > len(prior)
                    and event["utc"] == rows[-1][4], "Decision fork or duplicate")
            self.decisions[scope, event["candidate"]] = rows
            return
        if op == "issue":
            issue = event["issue"]
            require(pin(issue) and event["severity"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
                    and all(recovery.stable(k) != recovery.stable(issue) for k in self.issues),
                    "Finding identity conflict")
            self.issues[issue] = event
            return
        if op == "triage":
            issue, ac, cause, origin = (event[k] for k in ("issue", "ac", "cause", "origin"))
            item = self.issues.get(issue)
            require(item and item["scope"] == scope and "origin" not in item and pin(cause)
                    and at >= gates.utc(item["utc"]), "Register finding before triage")
            if issue in self.imported:
                row = self.imported[issue]
                require([scope, ac, issue, cause, origin] == row[:5], "Legacy assignment crosswalk mismatch")
            else:
                t = self.tickets.get(origin)
                require(t and t["scope"] == scope and ac in t["acs"] and (origin in self.failures and self.failures[origin]["issue"] == issue
                             or origin in self.returns and self.returns[origin]["utc"] <= item["utc"]), "Unknown original assignment or AC")
            key = scope, ac, recovery.stable(cause)
            require(self.causes.setdefault(key, issue) == issue, "Cause already registered")
            self.issues[issue] = dict(item, ac=ac, cause=cause, origin=origin, triaged=event["utc"])
            return
        if op == "reconcile":
            issue = event["issue"]
            require(issue in self.debts and self.imported[issue][0] == scope and
                    gates.ref(event["record"]) and event["record"].casefold() not in self.refs,
                    "Missing legacy stop or reconciliation evidence")
            self.refs.add(event["record"].casefold())
            del self.debts[issue]
            return
        key = event["id"]
        gates.attempt(scope, key)
        base, number = key.rsplit(".", 1)
        if op == "dispatch":
            self.authorize(event, base, int(number), at)
            return
        t = self.open.get(key)
        require(t and t["scope"] == scope and at >= gates.utc(t["utc"]),
                "Unknown, closed or out-of-order assignment " + key)
        ref = event["record"].casefold()
        require(gates.ref(ref) and ref not in self.refs, "Duplicate or invalid verdict or stop record")
        self.refs.add(ref)
        if op == "fail":
            item = self.issues.get(event["issue"])
            require(item and item["scope"] == scope and key not in self.wait and
                    (t["issue"] == "-" or event["issue"] == t["issue"]), "Register the failure first")
            self.failures[key] = event
            del self.open[key]
        elif op == "return":
            require(key not in self.wait and key not in self.returns and event["base"] == t["base"]
                    and event["lease"] == t["lease"] and event["actor"] == t["actor"]
                    and event["repo"] == t["repo"] and event["plan"] == t["plan"]
                    and (t["phase"] == "build" or event["candidate"] == t["base"])
                    and gates.paths(event["changed"]) <= gates.paths(t["owned"]),
                    "Return conflicts with assignment " + key)
            self.returns[key] = event
            del self.open[key]
        elif op in {"WAIT", "STOPPED", "BLOCKED", "UNBLOCK"}:
            last = self.wait.get(key, {})
            allowed = {"WAIT": {None}, "STOPPED": {"WAIT"}, "BLOCKED": {"STOPPED"},
                       "UNBLOCK": {"BLOCKED"}}
            require(last.get("op") in allowed[op] and event["utc"] >= last.get("utc", ""),
                    "Invalid stop or unblock transition")
            self.wait[key] = event
            if op == "STOPPED":
                self.stops[base] += 1
        else:
            raise ValueError("Unknown journal event")

    def authorize(self, t, base, number, at):
        key, action, role = t["id"], t["action"], t["role"]
        scope, issue = t["scope"], t["issue"]
        require(action in {"INITIAL", *RETRY},
                "Wrong operation for assignment")
        require(pin(t["lease"]) and pin(t["base"]) and pin(t["actor"]) and
                t["actor"].lower() not in gates.RESERVED and t["phase"] ==
                ("verify" if role in REVIEW else "build"), "Invalid authorization")
        person = t["actor"].casefold()
        existing = self.people.get(person)
        require(not existing or (existing[0] == t["phase"] and
                (t["phase"] == "build" or action == "RESUME" and existing[1] == base)),
                "Reviewer must be independent and fresh")
        self.people[person] = (t["phase"], base)
        previous = self.last.get(base)
        require(number == (int(previous.rsplit(".", 1)[1]) + 1 if previous else 1)
                and key not in self.tickets, "Unexplained assignment attempt")
        if previous:
            original = self.tickets[previous]
            require(all(t[k] == original[k] for k in ("scope", "role", "phase", "repo", "owned", "acs", "plan")),
                    "Retry changes assignment authority")
        if action in {"RESUME", "REPLACE"}:
            stop = self.wait.get(previous)
            require(stop and stop["op"] in {"STOPPED", "UNBLOCK"} and t["utc"] > stop["utc"]
                    and (self.stops[base] == 1 or stop["op"] == "UNBLOCK")
                    and all(t[k] == original[k] for k in ("base", "snapshot", "issue", "work", "lease")),
                    "Need stopped-writer evidence and unchanged assignment")
            require((t["actor"].casefold() == original["actor"].casefold()) == (action == "RESUME"),
                    "Resume the same actor or explicitly replace")
            if action == "REPLACE":
                require(base not in self.replaced and self.stops[base] == 1, "Replacement budget exhausted")
                self.replaced.add(base)
            del self.open[previous]
            del self.wait[previous]
            if issue != "-":
                self.repairs[issue] = key
        else:
            prior = self.returns.get(previous) or self.failures.get(previous)
            require(not previous or prior and t["utc"] > prior["utc"],
                    "Previous attempt must be closed")
            require(t["work"] == action, "Conflicting recovery action")
            if previous in self.failures:
                require(issue == self.failures[previous]["issue"], "Failed work needs linked recovery")
            if action in (*REPAIRS, "NO_CHANGE", "LINK"):
                item = self.issues.get(issue)
                require(item and item.get("origin") and item["scope"] == scope and item["ac"] in t["acs"]
                        and at > gates.utc(item["triaged"]) and issue not in self.debts,
                        "Missing triage, changed AC or stale repair")
                last = self.repairs.get(issue)
                closed = self.returns.get(last) or self.failures.get(last)
                require(not last or closed and t["utc"] > closed["utc"],
                        "Unfinished repair")
                if action in REPAIRS:
                    require(gates.paths(t["owned"]), "Assign writable files to code repair")
                    require(role not in REVIEW and scope != "release" and self.count[issue] < 3
                            and action == REPAIRS[self.count[issue]], "Invalid repair escalation or budget exhausted")
                    self.count[issue] += 1
                else:
                    require(len(t["reason"].strip()) >= 16 and gates.meaningful(t["reason"])
                            and t["owned"] == "-" and (action != "LINK" or scope == "release"),
                            "Supply a justified read-only disposition")
                self.repairs[issue] = key
            else:
                require(issue == "-" and action == ("RETEST" if previous else "INITIAL"),
                        "Unknown action or assignment sequence")
        require(len(self.open) < 3, "Three open assignments already")
        for other in self.open.values():
            require(not (scope == other["scope"] and t["phase"] != other["phase"]),
                    "Finish writer handoffs before review")
            require(t["lease"].casefold() != other["lease"].casefold() and
                    t["actor"].casefold() != other["actor"].casefold(), "Resource lease or actor conflict")
            if t["repo"].casefold() == other["repo"].casefold():
                require(not any(conflict(a, b) for a in gates.paths(t["owned"]) for b in
                                gates.paths(other["owned"])), "Conflicting file ownership")
        self.open[key] = self.tickets[key] = t
        self.last[base] = key

    def check_legacy(self):
        logs = recovery.read(self.plan)[1]
        rows = [r for entries in logs.values() for r in entries]
        require(not (rows or self.sequence) or self.legacy == digest(rows), "Unregistered recovery change")

    def holds(self, scope):
        for key, t in self.open.items():
            if t["scope"] == scope:
                yield self.wait.get(key, {}).get("op", "ACTIVE") + " assignment " + key
        for issue, action in self.debts.items():
            if self.imported[issue][0] == scope and action != "RESOLVED":
                yield f"Reconcile {issue} {action} {self.count[issue]}/3"

    def record(self, key, cid, record, actor, base, repo, lease, declared, stamp=None, chain=None):
        t = self.open.get(key)
        require(t and t["plan"] == self.plan.fingerprint, "Unknown or stale assignment")
        scope = t["scope"]
        scan = inputs.Scan()
        self.plan.expected(scope, cid, scan)
        data = manifest(self.plan, scope)
        require(cid == "v64-" + digest(data), "Manifest changed during return")
        if t["phase"] == "build":
            before = proof.read(self.plan.docs, t["snapshot"])
            after = scan.files[inside(self.plan.docs.resolve().parent, data["roots"][repo])]
            diff = changed(before, after)
            require(gates.paths(declared) == diff & gates.paths(t["owned"]), "Actual diff disagrees with return")
            if t["work"] in REPAIRS:
                require(declared != "-", "Code repair requires measured changes")
        if chain is None:
            import check
            results = check.evaluate(self.plan, self.plan.docs, scope)
            require(all(results[s].usable for s in self.plan.deps[scope]), "Prerequisites not cleared")
            chain = check.prerequisite_chain(self.plan, scope, results)
        scan.finish()
        return dict(op="return", id=key, scope=scope, candidate=cid, record=record,
                    actor=actor, base=base, repo=repo, lease=lease, plan=t["plan"],
                    changed=declared, utc=stamp or now(), chain=chain)

    def remember(self, report):
        scope, cid = field(report, "Scope"), field(report, "Candidate")
        gates.human_state(report, scope, cid, self.plan.testers)
        rows = gates.read_rows(report, "Human testing")
        require(rows and scope in self.plan.evidence, "No human event or unknown scope")
        require(len(rows) == len(self.decisions.get((scope, cid), [])) + 1,
                "Record exactly one new human event")
        self.commit(dict(op="decision", scope=scope, candidate=cid, rows=rows, utc=rows[-1][4]))


def current(plan):
    if not hasattr(plan, "registry"):
        plan.registry = Registry(plan)
    return plan.registry
