"""Project-wide record index. A single command reads each report once."""
from collections import defaultdict
from dataclasses import dataclass, field
import os
from pathlib import Path
import re

import gates
import proof
import state as journal
from inputs import inside, digest, pin
from workflow_records import Record, field as value, require, table


@dataclass
class Index:
    reports: dict = field(default_factory=dict)
    errors: dict = field(default_factory=lambda: defaultdict(list))
    notices: list = field(default_factory=list)
    holds: set = field(default_factory=set)
    events: dict = field(default_factory=dict)
    issues: dict = field(default_factory=lambda: defaultdict(dict))
    archives: dict = field(default_factory=dict)
    missing: dict = field(default_factory=dict)
    invalidated: dict = field(default_factory=dict)
    opened: dict = field(default_factory=lambda: defaultdict(list))
    resume: dict = field(default_factory=dict)


def files(docs):
    """History may be nested. Keep unrelated companion notes outside the report namespace."""
    for folder in ("reports", "history"):
        base = inside(docs, folder)
        if not base.exists():
            continue
        require(base.is_dir(), "Invalid " + folder)
        stack = [base]
        while stack:
            parent = stack.pop()
            with os.scandir(parent) as stream:
                entries = sorted(stream, key=lambda e: e.name)
            for entry in entries:
                require(not entry.is_symlink(), "Linked record in " + folder)
                path = Path(entry.path)
                if entry.is_dir():
                    stack.append(path)
                elif path.suffix.lower() == ".md":
                    require(entry.is_file(), "Invalid record " + path.name)
                    text = path.read_text(encoding="utf-8-sig")
                    named = re.fullmatch(r"S-\d{2,}|release", path.stem)
                    if named or text.startswith("# Verification report for ") or (
                            "## Human testing" in text and "Scope | Candidate | State | Actor" in text):
                        yield folder == "history", path, Record(text)


def ci_rows(text, detail, observed, label):
    """Join archived or live jobs to unambiguous local evidence and source rows."""
    jobs = gates.read_rows(text, "Jobs")
    if not jobs and not detail["jobs"]:
        return
    rows = [r for r in gates.read_rows(text, "Evidence") if r[0].startswith("ci.")]
    evidence = {k: (result, ref) for k, result, ref in rows}
    sources = {row[0]: row for row in observed}
    require(len(sources) == len(observed) and len(jobs) == len(rows) == len(evidence) and
            {j[0] for j in jobs} == evidence.keys() == detail["jobs"].keys(),
            "Ambiguous CI evidence " + label)
    for job, candidate, end, source in jobs:
        result, ref = evidence[job]
        require(source == ref and ref in sources, "Mismatched CI source " + job)
        _, _, observation, record, outcome = sources[ref]
        yield job, candidate, end, record, result, observation, outcome


def index(plan, proposed=None):
    idx = Index()
    plan.registry = reg = journal.Registry(plan)
    ci_ids, ci_logs, ci_runs, remembered = {}, {}, {}, set()
    terminals, pending = {}, {}
    replies, legacy, authors, reviewers, verdicts = {}, {}, defaultdict(set), {}, {}
    active, archived = set(), []
    registered = []
    expected_archives = proof.retained(plan.docs, registered)
    assignments, owners, runs, openings, responses = {}, {}, {}, {}, {}
    old_open, old_events = defaultdict(list), defaultdict(list)
    saved = defaultdict(set)
    issue_names = {}
    prior = {}
    proof_cache = {}
    def unique(registry, key, signature, reason):
        prev = registry.setdefault(key, signature)
        if prev != signature:
            conflict([signature[0], prev[0]], reason + " " + key)


    def conflict(scopes, reason):
        for scope in set(scopes) | {"release"}:
            if scope in plan.evidence and reason not in idx.errors[scope]:
                idx.errors[scope].append(reason)

    def decision(ref, signature, scope, old=False):
        parts = tuple(ref.casefold().split(":"))
        require(len(parts) == 3 or (old and len(parts) == 2), "Expected channel:conversation:message")
        key = (parts[0], parts[-1])
        previous = legacy.get(key) or replies.get(parts)
        if len(parts) == 2:
            for msg, prior in replies.items():
                if (msg[0], msg[-1]) == key:
                    previous = prior
                    break
            legacy[key] = signature, scope
        if previous and previous[0] != signature:
            conflict([scope, previous[1]], "Reused human decision " + ref)
        replies[parts] = signature, scope

    for ticket in reg.tickets.values():
        if ticket["phase"] == "build":
            authors[ticket["actor"].casefold()].add(ticket["scope"])
    for issue, item in reg.issues.items():
        registered.append((item["scope"], issue, item["severity"]))
    for issue, row in reg.imported.items():
        if reg.count[issue] and issue not in reg.issues:
            conflict([row[0]], "Register migrated product issue " + issue)
    for scope, issue, severity in registered:
        unique(issue_names, issue.casefold(), (scope, issue, severity), "Conflicting issue identity")
        idx.issues[scope][issue] = severity
        if scope not in plan.evidence:
            conflict([scope], "Unmapped retained issue " + issue)
    for item, (actor, ref) in plan.exclusions.items():
        decision(ref, ("OUT", item, actor), "release")
    def records():
        for old, path, text in files(plan.docs):
            if proposed and path == plan.docs / "reports" / (proposed[0] + ".md"):
                # Include the replaced revision for continuity and alias checks.
                prior[proposed[0]] = text
                yield True, path, text
                continue
            yield old, path, text
        if proposed:
            yield False, plan.docs / "reports" / (proposed[0] + ".md"), Record(proposed[1])

    for old, path, text in records():
        label = path.relative_to(plan.docs).as_posix()
        scope = path.stem
        if old:
            scope = value(text, "Scope")
            require(re.fullmatch(r"S-\d{2,}|release", scope), "Unknown historical scope " + label)
            if label.startswith("history/"):
                idx.archives[label] = digest(text)
                if label in expected_archives or re.fullmatch(proof.HASH, path.parent.name):
                    require(path.parent.name == digest(text) and path.stem == scope,
                            "Changed retained report " + label)
                saved[scope].add(digest(text))
        orphan = not old and (scope not in plan.evidence or path.parent != plan.docs / "reports"
                              or path.name != scope + ".md")
        if not old and not orphan:
            idx.reports[scope] = text
        try:
            events = gates.read_rows(text, "Human testing")
            if not old and not orphan:
                idx.events[scope] = events
            opening = ()
            for row in events:
                target, cid, action, actor, stamp, source = row
                require(target == scope, "Human decision belongs to another scope")
                if action == gates.WAITING:
                    opening = tuple(row)
                elif action != "RECHECK_REQUIRED":
                    decision(source, (opening, tuple(row)), scope, old)
            candidate = value(text, "Candidate")
            if old:
                require(text.strip().endswith("|") and all(not line.strip() or line.startswith("|")
                        for line in text.split("## Human testing\n")[-1].splitlines()),
                        "Malformed historical event table")
                require(re.fullmatch(r"v6[1234]-[0-9a-f]{64}", candidate), "Unknown historical candidate")
                require(text.startswith("# Verification report for " + scope + "\n"),
                        "Historical heading or scope mismatch")
                require(not re.fullmatch(r"S-\d{2,}|release", path.stem) or path.stem == scope,
                        "Archive filename mismatch")
            gates.human_state(text, scope, candidate, plan.testers, archived=old)
            for i, row in enumerate(events):
                if row[2] == gates.WAITING:
                    unique(openings, row[-1], (scope, tuple(row)), "Reused request")
                elif i and events[i-1][2] == gates.WAITING:
                    unique(responses, events[i-1][-1], (scope, tuple(row)), "Conflicting request closure")
            if events and candidate.startswith("v64-"):
                remembered_rows = reg.decisions.get((scope, candidate), [])
                if events == remembered_rows:
                    remembered.add((scope, candidate))
                elif not old or events != remembered_rows[:len(events)]:
                    conflict([scope], "Record or restore human events with dispatch.py remember")
            if old:
                if events:
                    if events[-1][2] in {gates.APPROVED, gates.WAITING}:
                        require(gates.utc(opening[4]) > gates.utc(value(text, "Completed")),
                                "Archived request precedes verification")
                    old_events[scope].append((candidate, events, text))
                    latest = idx.resume.get((scope, candidate), [])
                    if not latest or events[-1][4] > latest[-1][4]:
                        idx.resume[scope, candidate] = events
                    if events[-1][2] in gates.RETURNED and label.startswith("history/"):
                        previous = idx.invalidated.get(scope)
                        if not previous or events[-1][4] > previous[4]:
                            idx.invalidated[scope] = events[-1]

                    archived.append((label, scope, tuple(map(tuple, events))))
            elif orphan:
                state = events[-1][2] if events else "no decision"
                idx.notices.append(f"ORPHAN {label} / {state} / reconcile before handoff")
                conflict([scope], "Orphaned report " + label)
            else:
                active.add((scope, tuple(map(tuple, events))))
            findings = gates.read_rows(text, "Findings")
            for issue, severity, state, resolution, retest in findings:
                require(pin(issue) and severity in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
                        and state in {"OPEN", "RESOLVED"}, "Malformed finding " + issue)
                identity = (scope, issue, severity)
                unique(issue_names, issue.casefold(), identity, "Conflicting issue identity or severity")
                idx.issues[scope][issue] = severity
                if old and state == "OPEN":
                    old_open[scope].append((issue, text))
                    if value(text, "Completed") != "-":
                        idx.opened[scope, issue].append(gates.utc(value(text, "Completed")))
            if findings and scope not in plan.evidence:
                conflict([scope], "Unmapped historical findings " + label)
            rows = gates.read_rows(text, "Assignments")
            legacy_format = old and value(text, "Candidate").startswith("v61-")
            observed = (table(text, "Sources", "ID Method Observed Record") if legacy_format
                        else gates.read_rows(text, "Sources"))
            sources = {r[0]: r[3] for r in observed}
            if candidate.startswith(("v63-", "v64-")):
                key = value(text, "Proof")
                if key != "-":
                    if key not in proof_cache:
                        proof_cache[key] = proof.read(plan.docs, key)
                    detail = proof_cache[key]
                    text.envelope = detail
                    if candidate.startswith("v64-"):
                        require(detail["scope"] == scope and detail["candidate"] == candidate and
                                detail["plan"] == value(text, "Plan") and detail["chain"] == value(text, "Chain"),
                                "Proof identity mismatch")
                        for job, job_cid, end, record, result, observation, outcome in ci_rows(
                                text, detail, observed, label):
                            identity = proof.execution(detail, job, record)
                            signature = (scope, candidate, key, job, record.casefold())
                            require(job_cid == candidate, "Mismatched CI candidate")
                            unique(ci_runs, str(identity[:2]), (scope, candidate), "CI run reused across candidates")
                            unique(ci_ids, str(identity), signature, "Reused provider execution")
                            unique(ci_logs, record.casefold(), signature, "Reused CI record")
                            # Compare facts, not local aliases. A queued observation may
                            # precede completion, but cannot replace it on an active report.
                            reason = "Conflicting terminal CI " + job + " / " + record
                            if result == "PENDING":
                                if end != "-" or outcome not in {"PENDING", "PASS"}:
                                    conflict([scope], reason + " / invalid pending disposition")
                                if not old:
                                    pending[str(identity)] = (scope, reason)
                            else:
                                if result != outcome or (result == "PASS" and end == "-"):
                                    conflict([scope], reason + " / source outcome")
                                if result == "PASS" and observation != "VERIFIED":
                                    # Shared runner sources use a typed count in place of VERIFIED.
                                    counts = {run["executed"] for run in detail["runs"].values()
                                              if run["record"] == record}
                                    try:
                                        gates.check_observation(observation, job, counts)
                                    except ValueError:
                                        conflict([scope], reason + " / source observation")
                                unique(terminals, str(identity), (scope, result, observation, outcome), reason)
                            if end != "-":
                                unique(ci_logs, "end:" + record.casefold(), signature + (end,), "Changed CI completion")
                    elif old:
                        for job, _, _, source in gates.read_rows(text, "Jobs"):
                            unique(ci_logs, sources[source].casefold(), (scope, candidate, job), "Reused legacy CI log")
                    require(isinstance(detail.get("runs"), dict), "Missing runs")
                    if old and candidate.startswith("v64-"):
                        if scope == "release":
                            survey = proof.read(plan.docs, detail["survey"])
                            require(survey["candidate"] == candidate and gates.utc(survey["utc"]) <
                                    gates.utc(value(text, "Completed")), "Corrupt archived survey")
                        for row in rows:
                            if row[2] != "-":
                                closed = reg.returns.get(row[0])
                                require(closed and closed["candidate"] == candidate
                                        and closed["record"] == sources[row[-1]] and closed["actor"] == row[2],
                                        "Missing archived assignment return")
                    for target, run in detail["runs"].items():
                        require(isinstance(run, dict) and isinstance(run.get("id"), str), "Invalid run ID")
                        signature = (scope, candidate, target, key)
                        unique(runs, run["id"].casefold(), signature, "Reused execution")
                        require(isinstance(run.get("record"), str), "Missing runner record")
                        unique(runs, "log:" + run["record"].casefold(), (scope, candidate, key),
                               "Reused run record")
            for key, role, actor, phase, cid, acs, owned, changed, result, source in rows:
                if candidate.startswith(("v63-", "v64-")):
                    gates.attempt(scope, key)
                    base = key.rsplit(".", 1)[0]
                    unique(owners, base.casefold(), (scope, role, phase, acs, owned), "Reassigned ticket")
                    if actor != "-":
                        unique(assignments, key.casefold(), (scope, tuple((role, actor, phase, cid, acs,
                               owned, changed, result, source, sources.get(source)))), "Reused assignment attempt")

                actor = actor.casefold()
                if actor == "-":
                    continue
                if phase == "build":
                    authors[actor].add(scope)
                    if sources.get(source, "-") != "-":
                        unique(verdicts, sources[source].casefold(), (scope, cid, role, actor, key, source),
                               "Reused writer verdict")
                elif phase == "verify":
                    # An archival mirror of the very same verdict is not a second review.
                    signature = (scope, cid, role, actor, key, value(text, "Completed"), source, sources.get(source))
                    for registry, identifier in ((reviewers, actor), (verdicts, sources.get(source, "-").casefold())):
                        if identifier == "-":
                            continue
                        previous = registry.setdefault(identifier, signature)
                        if previous != signature:
                            conflict([scope, previous[0]], "Reviewer or verdict reused " + identifier)
        except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError) as exc:
            if old or orphan:
                idx.notices.append(f"UNKNOWN {label} / {exc}" + (" / " + gates.WAITING if gates.WAITING in text else ""))
                conflict([scope], "Reconcile unreadable history " + label)
            else:
                idx.holds.add(scope)
                conflict([scope], "human UNKNOWN / " + str(exc))
    for identity, (scope, reason) in pending.items():
        if identity in terminals:
            conflict([scope], reason + " / already completed")
    for scope, cid in reg.decisions.keys() - remembered:
        conflict([scope], "Missing remembered human history " + scope + " " + reg.decisions[scope, cid][-1][2])
    require(not expected_archives - idx.archives.keys(), "Missing retained history " +
            str(sorted(expected_archives - idx.archives.keys())))
    for s, text in idx.reports.items():
        try:
            found = {r[0]: r for r in gates.read_rows(text, "Findings")}
            absent = idx.issues[s].keys() - found.keys()
            if absent:
                idx.missing[s] = "HOLD / missing historical findings " + ", ".join(sorted(absent))
            for issue, old_text in old_open[s]:
                if issue in found and found[issue][2] == "RESOLVED":
                    old_time = value(old_text, "Completed")
                    if old_time != "-":
                        require(gates.utc(value(text, "Completed")) > gates.utc(old_time),
                                "Resolution must follow open finding " + issue)
                    if value(old_text, "Candidate").startswith(("v63-", "v64-")):
                        require(value(old_text, "Proof") != value(text, "Proof"), "Fresh retest needed " + issue)
            if s in prior and prior[s] != text and (gates.read_rows(prior[s], "Findings")
                                                     or gates.read_rows(prior[s], "Human testing")):
                require(digest(prior[s]) in saved[s], "Archive prior report before replacement")
            current = value(text, "Candidate")
            events = idx.events.get(s, [])
            for cid, past, old_text in old_events[s]:
                if cid == current and events[:len(past)] != past:
                    idx.missing[s] = "HOLD / restore prior human events for " + s
            history = idx.invalidated.get(s)
            if history and history[1] != current:
                require(gates.utc(value(text, "Completed")) > gates.utc(history[4]),
                        "Verification predates archived feedback")
        except ValueError as exc:
            idx.missing[s] = idx.missing.get(s, "") + " / " + str(exc)
    active.update((s, rows) for _, s, rows in archived if rows[-1][2] != gates.WAITING)
    for label, scope, events in archived:
        if events[-1][2] == gates.WAITING and not any(
                s == scope and rows[:len(events)] == events for s, rows in active):
            idx.notices.append(f"ARCHIVED {label} / {gates.WAITING} / reconcile")
            conflict([scope], "Archived open request " + label)
            idx.holds.add(scope)
    for s, findings in idx.issues.items():
        if s not in idx.reports and findings:
            idx.notices.append(f"OPEN / {s} / " + ", ".join(sorted(findings)))
    # A shared automation log may explain multiple results, never a person's judgment.
    for ref in reg.refs:
        if ref in ci_logs or "log:" + ref in runs:
            conflict([(ci_logs.get(ref) or runs["log:" + ref])[0]], "Reused journal verdict or recovery evidence " + ref)
    for k, signature in verdicts.items():
        for execution in (runs.get("log:" + k), ci_logs.get(k)):
            if execution:
                conflict([signature[0], execution[0]], "Automation log reused as verdict " + k)
    for actor in authors.keys() & reviewers.keys():
        conflict(authors[actor] | {reviewers[actor][0]}, "Author cannot review integrated work " + actor)
    return idx
