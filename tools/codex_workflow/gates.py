"""Strict report, assignment, recovery and human-decision records. No model or network calls."""
from datetime import datetime, timezone
import re
import os
import proof

from inputs import digest, pin, relative
import recovery as repair_log
from workflow_records import Record, field, names, require, table

WAITING = "AWAITING_HUMAN_TEST"
APPROVED = "HUMAN_APPROVED"
RETURNED = {"CHANGES_REQUESTED", "HUMAN_REJECTED", "RECHECK_REQUIRED"}
AGENT_NAMES = {"product_analyst", "architect", "ux_designer", "test_engineer",
               "implementer", "security", "qa", "code_reviewer", "platform_engineer"}
REVIEW = {"review": "code_reviewer", "qa": "qa", "security": "security"}
HEADERS = {
    "Evidence": "Check Result Evidence",
    "Runs": "Check Discovered Executed Failed Skipped Source",
    "Jobs": "Check Candidate UTC Source",
    "Assignments": "ID Role Actor Phase Candidate ACs Owned Changed Result Source",
    "Sources": "ID Method Observed Record Outcome",
    "Inventory": "Item Actor Quote Source",
    "Findings": "Issue Severity State Resolution Retest",
    "Human testing": "Scope Candidate State Actor UTC Reference",
}
EMPTY = {"Inventory", "Findings", "Human testing", "Jobs"}
BAD = {"pass", "fail", "blocked", "hold", "unverified", "unresolved", "open",
       "skip", "skipped", "missing", "awaiting", "na", "ok", "evidence", "error", "failed"}


def meaningful(value):
    return (value.strip().lower() not in BAD | {"-", "n/a", "tbd", "todo", "pending", "unknown", "none"}
            and not re.search(r"\[.*\]|\{\{|\b(?:TODO|TBD)\b", value, re.I))


def ref(value):
    # Short IDs point to immutable log entries. Narrative goes in the referenced observation.
    return isinstance(value, str) and 3 <= len(value) <= 128 and pin(value) and value.lower() not in BAD and not value.isdigit()


def utc(text):
    require(isinstance(text, str), 'Expected a UTC timestamp')
    require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", text), "Expected UTC time with seconds")
    when = datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    require(when <= datetime.now(timezone.utc), "Future event")
    return when


RESERVED = AGENT_NAMES | {"coordinator", "codex", "bot", "agent", "ai", "assistant", "worker",
                           "auto", "reviewer", "user-placeholder", "explorer", "default", "root", "parent"}


def decision_ref(source, channel):
    parts = source.split(":")
    return (len(parts) == 3 and parts[0] == channel and all(pin(x) and len(x) <= 128 for x in parts)
            and all(x.lower() not in BAD for x in parts[1:]))


def testers(text):
    result = {}
    if not re.search(r"^Testers\s*=", text, re.M):
        return result  # Legacy plan can be reviewed. It cannot clear a human decision.
    for entry in field(text, "Testers").split(","):
        actor, _, channel = entry.strip().partition("@")
        require(pin(actor) and actor.lower() not in RESERVED and actor.lower() not in {x.lower() for x in result} and pin(channel),
                "Expected unique authorized human tester alias@channel")
        result[actor] = channel
    return result


def read_rows(report, title):
    if isinstance(report, Record):
        if title not in report.sections:
            report.sections[title] = table(report, title, HEADERS[title], title in EMPTY)
        return report.sections[title]
    return table(report, title, HEADERS[title], title in EMPTY)


def test_keys(keys):
    return {k for k in keys if k == "tests" or k.startswith("comp.") and k.endswith(".tests")}


def roles(plan, scope):
    result = {role for key, role in REVIEW.items() if key in plan.evidence[scope]}
    if scope != "release":
        result.add("test_engineer")
        if "platform.engineer" in plan.evidence[scope]:
            result.add("platform_engineer")
        else:
            result.add("implementer")
    return result


def draft_tail(template, plan, scope, candidate):
    keys = plan.evidence[scope]
    sections = {
        "runs": [f"| {k} | - | - | - | - | - |" for k in sorted(test_keys(keys))],
        "jobs": [f"| {k} | {candidate} | - | - |" for k in sorted(keys) if k.startswith("ci.")],
        "sources": ["| - | - | - | - | - |"],
        "inventory": [f"| {k} | - | - | - |" for k in sorted(keys) if k.startswith("B-")],
        "assignments": []
    }
    acs = ",".join(sorted(k for k in keys if k.startswith("AC-")))
    for role in sorted(roles(plan, scope)):
        phase = "verify" if role in REVIEW.values() else "build"
        sections["assignments"].append(
            f"| A-{scope}-{os.urandom(16).hex()}.1 | {role} | - | {phase} | {candidate} | {acs} | - | - | BLOCKED | - |")
    tail = template[template.index("## Runs"):].strip()
    for name, lines in sections.items():
        slot = "{{" + name + "}}"
        require(tail.count(slot) == 1, "Invalid verification template " + name)
        tail = tail.replace(slot, "\n".join(lines))
    for title in list(HEADERS)[1:]:
        read_rows(tail, title)
    require("{{" not in tail and re.findall(r"^## (.*)$", tail, re.M) == list(HEADERS)[1:]
            and all(not l or l.startswith(("## ", "|")) for l in tail.splitlines()),
            "Malformed verification template")
    return tail


def paths(cell):
    if cell == "-":
        return set()
    items = [p.strip() for p in cell.split(",")]
    require(len(items) == len(set(items)) and all(relative(p) and p != "." for p in items),
            "Use unique repository-relative file paths")
    return set(items)


def attempt(scope, key):
    require(re.fullmatch(r"A-" + re.escape(scope) + r"-[a-f0-9]{32}\.[1-9][0-9]*", key),
            "Expected scoped assignment ID and attempt " + key)


def assignments(plan, scope, candidate, rows, evidence):
    required = roles(plan, scope)
    allowed = required.copy()
    if scope != "release":
        allowed.add("implementer")
        if "platform" in plan.flags[scope] and plan.platform != "OFF":
            allowed.add("platform_engineer")
    expected = {k for k in evidence if k.startswith("AC-")}
    ids, actors, covered, claims = set(), set(), {}, set()
    for key, role, actor, phase, cid, acs, owned, changed, result, source in rows:
        attempt(scope, key)
        require(role in allowed and pin(key) and key.casefold() not in ids and pin(actor)
                and actor.lower() not in RESERVED and actor.lower() not in actors and actor.lower() not in {t.lower() for t in plan.testers},
                "Missing, duplicate or unexpected assignment identity " + key)
        ticket = key.rsplit(".", 1)[0]
        require(ticket not in ids, "Multiple closing attempts for assignment " + ticket)
        ids.add(ticket)
        ids.add(key.casefold())
        actors.add(actor.lower())
        require(result == "PASS" and cid == candidate and ref(source), "Incomplete handoff " + key)
        subset = names(acs)
        require(subset and subset <= expected, "Incorrect criteria " + key)
        if role in REVIEW.values():
            require(phase == "verify" and role not in covered and owned == changed == "-",
                    "Expected one read-only review per role")
            check = next(k for k, v in REVIEW.items() if role == v)
            require(source == evidence[check], "Review disagrees with evidence for " + role)
        else:
            own = paths(owned)
            reg = getattr(plan, "registry", None)
            repo = reg.tickets.get(key, {}).get("repo", "") if reg else ""
            folded = {(repo.casefold(), p.casefold()) for p in own}
            require(phase == "build" and len(folded) == len(own)
                    and not folded & claims and paths(changed) <= own,
                    "Ownership conflict or unassigned write " + key)
            if role == "platform_engineer" and "platform.engineer" in evidence:
                require(source == evidence["platform.engineer"], "Unlinked platform contribution")
            claims.update(folded)
        covered.setdefault(role, set()).update(subset)
    require(required <= covered.keys(), "Missing mandatory assignments " + str(sorted(required - covered.keys())))
    for role, done in covered.items():
        if role in REVIEW.values() or role == "test_engineer":
            require(done == expected, "Incomplete criteria for " + role)
    if scope != "release":
        require(covered.get("implementer", set()) | covered.get("platform_engineer", set()) == expected,
                "Missing implementation coverage")


def check_observation(text, source, counts):
    """Closed positive grammar. Store full narrative at the cited record."""
    message = "Conflicting or unsupported observation " + source
    if not counts:
        require(text == "VERIFIED", message)
        return
    tokens = re.split(r",\s*", text.casefold())
    match = re.fullmatch(r"([0-9]+)(?: of ([0-9]+))? passed", tokens[0])
    require(match and {int(x) for x in match.groups() if x is not None} == counts
            and len(counts) == 1, message)
    require(len(tokens) == len(set(tokens)) and all(re.fullmatch(
        r"0 (?:failed|skipped|errors?|xfailed|xpassed)", x) for x in tokens[1:]), message)


def verify(plan, scope, candidate, report):
    expected = plan.evidence[scope]
    # Reject unknown headings and free-form overrides. Only typed rows determine status.
    require(re.findall(r"^## (.*)$", report, re.M) == list(HEADERS), "Missing or unexpected report section")
    prefix, body = report.split("## Evidence", 1)
    metadata = {f"# Verification report for {scope}"}
    if plan.arch.enabled:
        metadata |= {plan.arch.summary(scope), "Manifest = docs/candidates/" + scope + ".json"}
    require(all(prefix.splitlines().count(line) == 1 for line in metadata), "Missing or repeated report identity")
    for line in prefix.splitlines():
        require(not line or line in metadata or re.fullmatch(r"(Scope|Candidate|Mode|Plan|Inputs|Chain|Completed|Proof) = .+", line),
                "Unexpected report metadata")
    for line in body.splitlines():
        require(not line.strip() or line.startswith(("## ", "|")), "Unexpected narrative in gate record")
    rows = {name: read_rows(report, name) for name in list(HEADERS)[:-1]}
    evidence, pending = {}, set()
    for key, result, source in rows["Evidence"]:
        require(key not in evidence, "Duplicate evidence for " + key)
        if key.startswith("ci.") and result == "PENDING":
            pending.add(key)
        else:
            require(result == ("OUT OF SCOPE" if key in plan.out else "PASS"), key + " = " + result)
        require(ref(source), "Expected a source ID for " + key)
        evidence[key] = source
    require(evidence.keys() == expected,
            f"Missing {sorted(expected - evidence.keys())}, unexpected {sorted(evidence.keys() - expected)}")
    completed = utc(field(report, "Completed"))
    seen = set()
    for key, discovered, executed, failed, skipped, source in rows["Runs"]:
        require(all(re.fullmatch(r"[0-9]{1,12}", x) for x in (discovered, executed, failed, skipped))
                and int(discovered) == int(executed) > 0 and int(failed) == int(skipped) == 0
                and key not in seen and source == evidence.get(key), "Incomplete or conflicting test run " + key)
        seen.add(key)
    require(seen == test_keys(expected), "Missing or unexpected test run")
    seen = set()
    for key, cid, stamp, source in rows["Jobs"]:
        require(key not in seen and cid == candidate and source == evidence.get(key), "CI mismatch " + key)
        if key in pending:
            require(stamp == "-", "Pending job has completion time")
        else:
            finished = utc(stamp)
            if scope == "release" or scope in plan.blocking:
                require(finished <= completed, "CI completed after readiness")
        seen.add(key)
    require(seen == {k for k in expected if k.startswith("ci.")}, "Missing or unexpected CI observation")
    assignments(plan, scope, candidate, rows["Assignments"], evidence)
    reviews = [evidence[k] for k in REVIEW if k in evidence]
    require(len(reviews) == len({s.casefold() for s in reviews}), "Each reviewer needs a separate verdict")
    writers = {row[-1].casefold() for row in rows["Assignments"] if row[3] == "build"}
    require(not writers.intersection(s.casefold() for s in reviews), "Writer cannot supply review verdict")
    methods = {r[0]: r[1] for r in rows["Sources"]}
    for row in rows["Assignments"]:
        if row[3] == "build" and row[7] == "-":
            method = methods.get(row[-1], "")
            require(method.startswith("no-change ") and meaningful(method[10:]),
                    "Explain a no-change contribution " + row[0])
    require(len(writers) == sum(row[3] == "build" for row in rows["Assignments"]),
            "Distinct writer receipts required")
    inventory = set()
    for item, actor, quote, source in rows["Inventory"]:
        require(scope == "release" and item not in inventory and item in plan.locators
                and actor == next(row[2] for row in rows["Assignments"] if row[1] == "qa")
                and quote == plan.locators[item] and source == evidence[item],
                "Reconcile independent QA inventory " + item)
        inventory.add(item)
    require(inventory == {k for k in expected if k.startswith("B-")}, "Missing independent brief inventory")
    sources = set(evidence.values()) | {r[-1] for r in rows["Assignments"]}
    judgments = {r[-1]: r for r in rows["Assignments"]}
    issues = set()
    for issue, severity, state, resolution, retest in rows["Findings"]:
        require(pin(issue) and issue not in issues and severity in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
                and state == "RESOLVED" and ref(resolution) and ref(retest) and retest != resolution,
                "Unresolved or incomplete finding " + issue)
        require(resolution in judgments and retest in judgments
                and judgments[retest][1] in {"test_engineer", *REVIEW.values()}
                and (scope == "release" or judgments[resolution][3] == "build"),
                "Require separate assignment receipts for fix and independent retest " + issue)
        issues.add(issue)
        sources.update((resolution, retest))
    pending_only = {evidence[j] for j in pending} - {v for k, v in evidence.items() if k not in pending}
    pending_only -= {r[-1] for r in rows["Assignments"]}
    pending_only -= {v for r in rows["Findings"] for v in r[-2:]}
    counts = {}
    for key, discovered, executed, failed, skipped, source in rows["Runs"]:
        counts.setdefault(source, set()).add(int(executed))
    seen, verdicts = set(), set()
    logs = {row[3].casefold() for row in rows["Sources"] if row[0] in counts}
    for key, method, observed, record, outcome in rows["Sources"]:
        require(key in sources and key not in seen and meaningful(method) and ref(record)
                and len(method) >= 3 and len(observed) >= 5 and meaningful(observed),
                "Incomplete or duplicate observation " + key)
        require(outcome == ("PENDING" if key in pending_only else "PASS"),
                "Contradictory typed outcome " + key)
        if key in judgments:
            require(not re.search(r"(?i)\b(?:rejected|reject|changes requested|failed|blocked|hold|unverified)\b", method),
                    "Conflicting verdict method " + key)
            require(key not in counts, "Runner output cannot serve as an assignment verdict")
            require(record.casefold() not in logs | verdicts, "Duplicate verdict record")
            verdicts.add(record.casefold())
        if key not in pending_only:
            check_observation(observed, key, counts.get(key))
        seen.add(key)
    require(seen == sources, "Missing observations " + str(sorted(sources - seen)))
    proof.verify(plan, scope, candidate, report, rows, completed)
    if pending:
        return 3, "CI PENDING " + ", ".join(sorted(pending)) + (" (blocks dependents)" if scope in plan.blocking else "")
    return 0, "Recorded checks complete"


def human_state(report, scope, candidate, authorized=None, ready=None, archived=False):
    """Return the latest event. Validate each transition including historical decisions."""
    state, current, last, binding, opened = None, None, None, None, None
    replies, invalidated = set(), None
    for target, cid, action, actor, stamp, source in read_rows(report, "Human testing"):
        require(target == scope, "Human decision belongs to another scope")
        legacy = archived and candidate.startswith("v61-")
        require(cid == candidate and re.fullmatch(r"v6[1234]-[a-f0-9]{64}", cid), "Bad decision candidate")
        when = utc(stamp)
        require(last is None or when > last, "Decisions out of order")
        last = when
        if action in {WAITING, "RECHECK_REQUIRED"}:
            require(actor == "coordinator", "Only coordinator records requests or invalidation")
            if action == WAITING:
                require(state is None or state in RETURNED, "Invalidate previous decision first")
                prefix = "ready-" if legacy else "ready-v2-" if candidate.startswith("v62-") else "ready-v3-" if candidate.startswith("v63-") else "ready-v4-"
                if prefix in {"ready-v3-", "ready-v4-"}:
                    selected = source[len(prefix):-65]
                    require(authorized and selected in authorized, "Unknown selected tester (human tester)")
                    prefix += selected + "-"
                else:
                    selected = next(iter(authorized)) if authorized and len(authorized) == 1 else None
                require(re.fullmatch(re.escape(prefix) + "[a-f0-9]{64}", source), "Missing readiness binding")
                binding, opened = source, when
            else:
                require(ref(source) and current == cid and state in {WAITING, APPROVED},
                        "Invalid revocation")
        else:
            require(action in {APPROVED, "CHANGES_REQUESTED", "HUMAN_REJECTED"}
                    and cid == current and (state == WAITING or state == APPROVED and action in RETURNED),
                    "No matching open human request")
            reference = source.replace(":", ":legacy:", 1) if legacy and source.count(":") == 1 else source
            require(authorized and decision_ref(reference, authorized.get(actor)) and source.casefold() not in replies,
                    "Verify authorized human tester and unique channel:conversation:message")
            require(selected == actor, "Reply must come from selected tester / retain and reconcile feedback")
            replies.add(source.casefold())
        if action in RETURNED:
            invalidated = when
        state, current = action, cid
    if current and current != candidate:
        return "STALE"
    if ready is not None and state in {APPROVED, WAITING}:
        completed = utc(field(report, "Completed"))
        if ready != binding or opened <= completed or (invalidated and invalidated >= completed):
            return "STALE"
    return state


def binding(plan, scope, report, guide, events):
    """Canonical typed record, called only after evidence and identity validation."""
    metadata = {k: field(report, k) for k in ("Scope", "Candidate", "Mode", "Plan", "Inputs", "Chain", "Completed", "Proof")}
    rows = {k: read_rows(report, k) for k in HEADERS if k != "Human testing"}
    if scope != "release" and scope not in plan.blocking:
        rows["Evidence"] = [row for row in rows["Evidence"] if not row[0].startswith("ci.")]
        rows["Jobs"] = []
        keep = {row[-1] for name in ("Evidence", "Assignments", "Runs", "Inventory") for row in rows[name]}
        keep.update(val for row in rows["Findings"] for val in row[-2:])
        rows["Sources"] = [row for row in rows["Sources"] if row[0] in keep]
    match = re.search(r"^## Reply as (\S+) via ", guide, re.M)
    selected = match[1] if match else "internal"
    import state
    reg = state.Registry(plan) if not hasattr(report, "sections") else state.current(plan)
    # Exclude decision events to avoid a circular digest. Bind the exact work history.
    operations = [e for e in reg.history[scope] if e["op"] != "decision"]
    return "ready-v4-" + selected + "-" + digest(["verified-v4", metadata, rows, guide, events, operations])


def readiness(plan, scope, report, guide):
    return binding(plan, scope, report, guide, repair_log.read(plan)[1][scope])


def recovery(plan):
    return repair_log.read(plan)[0]
