"""Append-only recovery record validation. No execution or automatic retry."""
from collections import defaultdict
import re

from inputs import inside, pin
from workflow_records import require, table

COLUMNS = "Scope AC Issue Cause Assignment Candidate Action Evidence"
ATTEMPTS = ("REPAIR", "SPECIALIST", "REDESIGN")


def stable(value):
    return re.sub("[^a-z0-9]", "", value.casefold())


def read(plan):
    path = inside(plan.docs, "recovery.md")
    require(path.is_file(), "Initialize docs/recovery.md or restore prior log before checking")
    text = path.read_text(encoding="utf-8-sig")
    require(text.strip().endswith("|") and all(not line.strip() or line.startswith(("# ", "## ", "|"))
            for line in text.splitlines()), "Malformed recovery log")
    progress = inside(plan.docs, "progress.md")
    if progress.exists():
        legacy = progress.read_text(encoding="utf-8-sig")
        require("RecoveryLog = docs/recovery.md" in legacy or not re.search(r"\bBLOCKED\b|failed repairs", legacy, re.I),
                "Reconcile legacy BLOCKED progress into recovery.md")
    require(re.findall(r"^## (.*)$", text, re.M) == ["Recovery"], "Unexpected recovery heading")
    rows = table(text, "Recovery", COLUMNS, allow_empty=True)
    history, causes, owners, evidence = {}, {}, {}, set()
    tickets = {}
    by_scope = defaultdict(list)
    for row in rows:
        scope, ac, issue, cause, assignment, cid, action, source = row
        require(scope in plan.evidence and ac in plan.evidence[scope] and ac.startswith("AC-")
                and all(pin(x) for x in (issue, cause, assignment, cid, source))
                and len(source) >= 3 and not source.isdigit() and source.lower() not in {"pass", "fail", "error", "blocked"}, "Invalid recovery key or evidence")
        key = (scope, ac, stable(cause))
        identity, ticket = stable(issue), stable(assignment)
        require(causes.setdefault(key, identity) == identity and owners.setdefault(identity, key) == key,
                "Changed recovery identity " + issue)
        require(tickets.setdefault(ticket, identity) == identity, "Do not reuse an interrupted assignment")
        count, state, last, waits, replacements = history.get(key, (0, "", ticket, 0, 0))
        require(source.casefold() not in evidence, "Duplicate recovery evidence")
        evidence.add(source.casefold())
        require(ticket == last, "Retain original assignment through recovery " + issue)
        if action in ATTEMPTS:
            require(state not in {"WAIT", "STOPPED", "BLOCKED"} and count < 3 and action == ATTEMPTS[count],
                    "Repair escalation invalid or exhausted for " + cause)
            count += 1
        elif action == "WAIT":
            require(state not in {"WAIT", "STOPPED", "BLOCKED"}, "Reconcile interrupted assignment")
            waits += 1
        elif action == "STOPPED":
            require(state == "WAIT", "Confirm interrupted writer before replacement")
        elif action in {"REPLACE", "RESUME"}:
            require(state == "STOPPED" and waits == 1 and replacements == 0,
                    "Need stopped-writer evidence or explicit changed condition")
            replacements += int(action == "REPLACE")
        elif action == "BLOCKED":
            require(state not in {"WAIT", "BLOCKED"}, "Need a stop receipt before blocking or resuming")
        elif action == "UNBLOCK":
            require(state == "BLOCKED", "Missing blocker or changed condition")
        elif action == "RESOLVED":
            require(state not in {"", "WAIT", "STOPPED", "BLOCKED", "RESOLVED"},
                    "No active retest or unresolved interruption")
        else:
            raise ValueError("Unknown recovery action " + action)
        history[key] = count, action, ticket, waits, replacements
        by_scope[scope].append(row)
    blocked = defaultdict(list)
    for (scope, ac, cause), (count, state, ticket, waits, replacements) in history.items():
        if state != "RESOLVED":
            label = "budget exhausted" if count == 3 else f"{count}/3"
            blocked[scope].append(f"{ac}/{cause} {state} {label} / {ticket} replacements {replacements}/1")
    return blocked, by_scope
