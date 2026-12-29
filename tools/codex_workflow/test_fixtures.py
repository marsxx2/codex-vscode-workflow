"""Synthetic unit-test data only. Call exclusively inside a fresh disposable fixture."""
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
import shutil
import tempfile

import check
import dispatch
import state
import recovery
import gates
import inputs
import proof


def disposable(docs):
    # Keep test helpers away from the installed project and its active reports.
    root = Path(tempfile.gettempdir()).resolve()
    target = docs.resolve()
    if not target.is_relative_to(root) or target == check.DEFAULT_DOCS.resolve():
        raise ValueError("Synthetic fixtures require a separate temporary test directory")


def setup(docs):
    disposable(docs)
    shutil.copyfile(check.DEFAULT_DOCS / "retained-template.txt", docs / "retained.txt")
    shutil.copyfile(check.DEFAULT_DOCS / "recovery-template.md", docs / "recovery.md")


def manifest(plan, scope, label="fixture1"):
    docs = plan.docs
    disposable(docs)
    folder = docs / "candidates"
    folder.mkdir(exist_ok=True)
    roots = plan.arch.template(scope)["roots"]
    bindings = []
    for repo in roots:
        name = f"{docs.name}/sample/{repo}"
        root = docs.parent / name
        root.mkdir(parents=True, exist_ok=True)
        source = root / "notes.py"
        if not source.exists():
            source.write_text("# disposable synthetic input\n", encoding="utf-8")
        bindings.append(repo + "=" + name)
    data = inputs.freeze(plan.arch, scope, label, bindings)
    for key in ("repositories", "components"):
        data[key] = {k: k + "-42" for k in data[key]}
    path = folder / (scope + ".json")
    path.write_text(json.dumps(data), encoding="utf-8")
    return path, plan.arch.candidate(scope)


def times(plan, scope, offset=0):
    number = (plan.order + ["release"]).index(scope)
    start = datetime(2025, 12, 31, 22) + timedelta(hours=4 * (number - 1))
    return [(start + timedelta(hours=i, seconds=offset)).strftime("%Y-%m-%dT%H:%M:%SZ") for i in range(3)]


def observations(plan, text, pending=()):
    scope = check.field(text, "Scope")
    job, completed, _ = times(plan, scope)
    prefix = "actor-" if scope == "S-01" else f"actor-{scope}-"
    qa = None
    ordinal = 0
    rows = []
    for line in text.splitlines():
        if line.endswith("| BLOCKED | Awaiting evidence |"):
            name = line.split("|")[1].strip()
            result = "OUT OF SCOPE" if name in plan.out else "PENDING" if name in pending else "PASS"
            line = f"| {name} | {result} | synthetic-{name} |"
        elif line.endswith("| - | - | - | - | - |") and line != "| - | - | - | - | - |":
            key = line.split("|")[1].strip()
            line = f"| {key} | 2 | 2 | 0 | 0 | synthetic-{key} |"
        elif line.startswith("| ci.") and line.endswith("| - | - |"):
            key = line.split("|")[1].strip()
            when = "-" if key in pending else job
            line = line.replace("| - | - |", f"| {when} | synthetic-{key} |")
        elif line.startswith("| A-"):
            _, role = [v.strip() for v in line.split("|")[1:3]]
            ordinal += 1
            key = "A-" + str(ordinal)
            ref = "synthetic-" + ("review" if role == "code_reviewer" else role)
            if role == "qa":
                qa = prefix + key
            if role == "platform_engineer":
                ref = "synthetic-platform.engineer"
            line = line.replace("| - |", f"| {prefix}{key} |", 1).replace("| BLOCKED | - |", f"| PASS | {ref} |")
        elif line.startswith("| B-") and line.endswith("| - | - | - |"):
            item = line.split("|")[1].strip()
            line = f"| {item} | {qa} | {plan.locators[item]} | synthetic-{item} |"
        rows.append(line.replace("Completed = -", "Completed = " + completed))
    sources = sorted({line.split("|")[-2].strip() for line in rows if "| synthetic-" in line})
    entries = []
    for i, key in enumerate(sources):
        outcome = "PENDING" if key[10:] in pending else "PASS"
        method = "fixture procedure"
        if key in {"synthetic-implementer", "synthetic-test_engineer", "synthetic-platform.engineer"}:
            method = "no-change fixture verification"
        observed = "2 passed" if key[10:] in gates.test_keys(plan.evidence[scope]) else "VERIFIED"
        entries.append(f"| {key} | {method} | {observed} | log-{scope}-{i} | {outcome} |")
    result = ("\n".join(rows) + "\n").replace("| - | - | - | - | - |\n\n## Inventory",
                                             "\n".join(entries) + "\n\n## Inventory")


    reg = state.Registry(plan)
    suffix = "-v" + str(reg.sequence) if any(t["scope"] == scope for t in reg.tickets.values()) else ""
    if suffix:
        result = result.replace("log-" + scope + "-", "log-" + scope + suffix + "-")
        result = result.replace("actor-", "actor" + suffix + "-")
    prepare(plan, result)
    return certify(plan, result, suffix)


def shift(stamp, seconds):
    return (datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ") +
            timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def prepare(plan, report, retry=False, issue=None, root=None, reason=None, action="NO_CHANGE"):
    """Simulate explicit dispatch and returns separately from editing or re-sealing reports."""
    disposable(plan.docs)
    reg = state.Registry(plan)
    scope, cid = (check.field(report, k) for k in ("Scope", "Candidate"))
    completed = check.field(report, "Completed")
    earlier = shift(completed, -5 if scope == "release" else -2) if retry else shift(times(plan, scope)[0], -5)
    records = {r[0]: r[3] for r in gates.read_rows(report, "Sources")}
    default = state.manifest(plan, scope)["roots"]
    repo = next(iter(default))
    for key, role, actor, phase, candidate, acs, owned, diff, _, source in gates.read_rows(report, "Assignments"):
        remedy = issue and role == "implementer"
        command = action if remedy else "RETEST" if retry else "INITIAL"
        start = shift(earlier, -5) if remedy else earlier
        base = cid if phase == "verify" else "base-1"
        location = (root or default[repo]) if phase == "build" else None
        ticket = dispatch.authorization(reg, scope, role, base, "lease-" + actor, owned, key,
            actor=actor, repo=repo, root=location, action=command, stamp=start, criteria=acs,
            issue=issue if remedy else "-", reason=reason or "")
        reg.commit(ticket)
        stamp = shift(completed, -1) if scope == "release" else completed
        if phase == "build" and role != "test_engineer":
            stamp = start
        event = reg.record(key, cid, records[source], actor, base, ticket["repo"], ticket["lease"],
                           diff, stamp, check.field(report, "Chain"))
        reg.commit(event)


def certify(plan, report, suffix="", time=None):
    disposable(plan.docs)
    data = proof.skeleton(report)
    scope = data["scope"]
    job = time or times(plan, scope)[0]
    data["environment"] = json.loads((plan.docs / "candidates" / (scope + ".json")).read_text())["environment"]
    sources = {r[0]: r[3] for r in gates.read_rows(report, "Sources")}
    for target, count, _, _, _, source in gates.read_rows(report, "Runs"):
        data["runs"][target] = dict(id=f"run-{scope}-{target}{suffix}", record=sources[source],
                                   command=plan.commands[target], target=target, started=shift(job, -1), finished=job, exit=0,
                                   discovered=int(count), executed=int(count), passed=int(count),
                                   failed=0, errors=0, skipped=0, xfail=0, xpass=0)
    data["starts"] = {k: shift(job, -1) for k in data["starts"]}
    for k, info in data["jobs"].items():
        info.update(provider="fixture-ci", run="job-" + scope + suffix, attempt=1)
    if scope == "release":
        qa = next(r[2] for r in gates.read_rows(report, "Assignments") if r[1] == "qa")
        survey = dict(source=proof.source_id(plan.docs), actor=qa, candidate=data["candidate"], utc=shift(check.field(report, "Completed"), -2), isolated=True,
                      items=[dict(quote=q, outcome="synthetic item", disposition="EXCLUDED" if k in plan.out else "REQUIRED")
                             for k, q in plan.locators.items()])
        data["mapping"] = {str(i): k for i, k in enumerate(plan.locators)}
        data["survey"] = proof.seal(plan.docs, survey)
    return re.sub(r"(?m)^Proof = .*$", "Proof = " + proof.seal(plan.docs, data), report)


def retest(plan, path, stamp="2026-01-01T00:00:05Z", issue=None, reason=None):
    text = path.read_text()
    scope = check.field(text, "Scope")
    proof.archive(plan.docs, scope)
    text = re.sub(r"(?m)^Completed = .*$", "Completed = " + stamp, text)
    text = re.sub(r"actor(-v[0-9]+)?-", r"fresh\1-", text).replace("log-", "newlog-")
    text = re.sub(r"(A-(?:S-\d+|release)-[a-f0-9]{32})\.1 ", r"\1.2 ", text)
    if issue:
        text = text.replace("OPEN | - | -", "RESOLVED | synthetic-implementer | synthetic-test_engineer")
    for job, _, end, source in gates.read_rows(text, "Jobs"):
        text = text.replace(f"{end} | {source} |", f"{shift(stamp, -3 if scope == 'release' else -1)} | {source} |")
    earlier = (datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ") - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if scope == "release":
        earlier = shift(stamp, -4)
    prepare(plan, text, retry=True, issue=issue, reason=reason)
    path.write_text(certify(plan, text, "-retry", earlier))


def triage(plan, path, issue="BUG-7", severity="HIGH"):
    text = path.read_text()
    origin = next(r[0] for r in gates.read_rows(text, "Assignments") if r[1] == "implementer")
    when = shift(check.field(text, "Completed"), 1)
    scope = check.field(text, "Scope")
    proof.register(plan.docs, scope, issue, severity, when)
    state.Registry(plan).commit(dict(op="triage", scope=scope, issue=issue, ac="AC-01",
                                     cause="misread-condition", origin=origin, utc=when))


def resolve(plan, path):
    triage(plan, path)
    retest(plan, path, "2025-12-31T19:30:00Z", "BUG-7",
           "Reproduced correct behavior under documented requirements")


def event(plan, scope, decision, cid=None, actor=None, reference=None):
    docs = plan.docs
    disposable(docs)
    path = docs / "reports" / (scope + ".md")
    text = path.read_text(encoding="utf-8")
    if not cid:
        cid = check.field(text, "Candidate")
    count = len(gates.read_rows(text, "Human testing"))
    if actor is None:
        actor = "coordinator" if decision in (check.WAITING, "RECHECK_REQUIRED") else "tester1"
    if reference is None:
        reference = f"chat:demo:reply-{scope}-{count}"
        if decision == check.WAITING:
            guide = check.guide(plan, docs, scope, cid)
            guide = re.sub(r"\[.+?\]", "Synthetic fixture step", guide)
            dest = docs / "human-tests" / f"{scope}-{cid}.md"
            dest.parent.mkdir(exist_ok=True)
            dest.write_text(guide, encoding="utf-8")
            reference = gates.readiness(plan, scope, text, guide)
        elif decision == "RECHECK_REQUIRED":
            reference = "drift-log"
    text = text.rstrip() + f"\n| {scope} | {cid} | {decision} | {actor} | {times(plan, scope, count * 2 + (5 if count >= 3 or count == 2 and decision == check.WAITING else 0))[2]} | {reference} |\n"
    path.write_text(text, encoding="utf-8")
    try:
        state.Registry(plan).remember(text)
    except ValueError:
        # Malformed transitions deliberately submitted by negative cases remain on disk.
        pass


def split(plan, path, original):
    """Two preauthorized writers, disjoint deleted files, one frozen candidate."""
    disposable(plan.docs)
    root = plan.docs / "sample/project"
    base = plan.docs / "snapshot"
    shutil.copytree(root, base)
    text = original.replace("actor-", "split-").replace("log-", "splitlog-")
    rows = gates.read_rows(text, "Assignments")
    for key, role, actor, *rest in rows:
        new = "A-S-01-" + dispatch.uuid4().hex + ".1"
        text = text.replace(key, new)
        if role in {"implementer", "test_engineer"}:
            name = "src/app.py" if role == "implementer" else "tests/app.py"
            line = next(l for l in text.splitlines() if new in l)
            text = text.replace(line, line.replace("| - | - |", f"| {name} | {name} |"))
    # Use actual deletions from the authorized base, leaving frozen product unchanged.
    for name in ("src/app.py", "tests/app.py"):
        target = base / name
        target.parent.mkdir()
        target.write_text("pass")
    text = text.replace("no-change fixture verification", "measured deletions")
    prepare(plan, text, root=base.relative_to(plan.docs.parent).as_posix())
    text = certify(plan, text, "-split")
    path.write_text(text)
    return text


def interruption(plan, twice=False):
    """A stopped worker, confirmed replacement and optionally another pause."""
    disposable(plan.docs)
    r = state.Registry(plan)
    scope = "S-00"
    alias = next(iter(plan.arch.template(scope)["roots"]))
    root = state.manifest(plan, scope)["roots"][alias]
    start = times(plan, scope)[0]
    cid = plan.arch.candidate(scope)
    actor = "interrupted-thread"
    t = dispatch.authorization(r, scope, "implementer", "base-old", "box-x", actor=actor,
                               repo=alias, root=root, stamp=shift(start, -70))
    r.commit(t)
    for i in range(1 + int(twice)):
        actions = ["WAIT", "STOPPED"] + (["BLOCKED", "UNBLOCK"] if i else [])
        for j, op in enumerate(actions):
            r.commit(dict(op=op, scope=scope, id=t["id"], record=f"stop-{i}-{j}",
                          utc=shift(start, -60 + 15*i + j)))
        actor = "replacement-thread"
        t = dispatch.authorization(r, scope, "implementer", "base-old", "box-x", actor=actor, repo=alias,
                                   action="RESUME" if i else "REPLACE", root=root,
                                   attempt=t["id"].rsplit(".", 1)[0] + "." + str(i+2),
                                   stamp=shift(start, -50 + 15*i))
        r.commit(t)
    r.commit(r.record(t["id"], cid, "completed-stop", actor, "base-old", alias, "box-x",
                      "-", shift(start, -30), "-"))
    return t
