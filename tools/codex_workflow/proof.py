"""Content-addressed proofs, retained reports and journaled issue intake."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

from inputs import digest, inside, unique_object, pin
from workflow_records import field, require

DOCS = Path(__file__).resolve().parents[2] / "docs"
HASH = r"[0-9a-f]{64}"
COUNTS = "exit discovered executed passed failed errors skipped xfail xpass".split()


def object_keys(obj, keys, label):
    require(type(obj) is dict and set(obj) == set(keys), "Wrong fields in " + label)


def read(docs, key):
    require(isinstance(key, str) and re.fullmatch(HASH, key), "Missing proof digest")
    path = inside(docs, "proofs/" + key + ".json")
    require(path.is_file(), "Missing proof " + key)
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    require(digest(data) == key and isinstance(data, dict), "Changed proof " + key)
    return data


def publish(path, text):
    """Create only. A failed write leaves no partial final file."""
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.read_text(encoding="utf-8") == text, "Content conflict " + path.name)
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(text)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            tmp.close()
            name.unlink(missing_ok=True)
            raise
    try:
        os.link(name, path)
    finally:
        name.unlink(missing_ok=True)


def seal(docs, obj):
    require(type(obj) is dict, "Expected a JSON object")
    key = digest(obj)
    publish(inside(docs, "proofs/" + key + ".json"),
            json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return key


def retained(docs, issues=None):
    path = inside(docs, "retained.txt")
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    require(lines and lines[0] == "v63 retained reports", "Restore retained.txt")
    result = set()
    for line in lines[1:]:
        if line.startswith("issue "):
            match = re.fullmatch(r"issue (S-\d{2,}|release) ([a-zA-Z0-9_.-]+) (LOW|MEDIUM|HIGH|CRITICAL)", line)
            require(match and pin(match[2]), "Malformed retained finding")
            if issues is not None:
                issues.append(match.groups())
            continue
        require(re.fullmatch(r"(?:S-\d{2,}|release) [a-f0-9]{64}", line), "Incomplete archive entry")
        scope, key = line.split()
        result.add(f"history/{key}/{scope}.md")
    return result


def register(docs, scope, issue, severity, stamp=None):
    import check
    import state
    reg = state.Registry(check.Plan(docs))
    require(scope in reg.plan.evidence, "Unknown scope")
    if issue in reg.issues:
        row = reg.issues[issue]
        require((row["scope"], row["severity"]) == (scope, severity), "Finding identity conflict")
        return
    reg.commit(dict(op="issue", scope=scope, issue=issue, severity=severity, utc=stamp or state.now()))


def archive(docs, scope):
    require(re.fullmatch(r"S-\d{2,}|release", scope), "Unknown scope")
    text = inside(docs, "reports/" + scope + ".md").read_text(encoding="utf-8-sig")
    require(field(text, "Scope") == scope, "Check scope before archiving")
    key = digest(text)
    rel = f"history/{key}/{scope}.md"
    known = retained(docs)
    publish(inside(docs, rel), text)
    # Snapshot first. An interrupted append leaves the report visible in history.
    if rel not in known:
        with inside(docs, "retained.txt").open("a", encoding="utf-8", newline="\n") as log:
            log.write(scope + " " + key + "\n")
            log.flush()
            os.fsync(log.fileno())
    return rel


def source_id(docs):
    brief = inside(docs, "product-overview.md").read_text(encoding="utf-8-sig")
    extra = inside(docs, "approved-changes.md")
    return digest([brief, extra.read_text(encoding="utf-8-sig") if extra.exists() else ""])


def inventory(plan, candidate, actor, data, completed):
    from gates import utc, meaningful
    require(not plan.unanchored, "Unmatched source lines " + str(plan.unanchored))
    survey = read(plan.docs, data["survey"])
    object_keys(survey, "actor candidate utc isolated items source".split(), "source inventory")
    require(survey["source"] == source_id(plan.docs) and survey["actor"] == actor and survey["candidate"] == candidate
            and survey["isolated"] is True and utc(survey["utc"]) < completed,
            "Check independent QA identity, isolation and time")
    items = survey["items"]
    require(isinstance(items, list) and items, "Missing source inventory")
    object_keys(data["mapping"], map(str, range(len(items))), "QA mapping")
    matched, context = set(), set()
    for i, item in enumerate(items):
        object_keys(item, ("quote", "outcome", "disposition"), "inventory item")
        quote, outcome = item["quote"], item["outcome"]
        require(isinstance(quote, str) and quote.strip() and quote in plan.original
                and isinstance(outcome, str) and meaningful(outcome) and outcome.strip()
                and not re.search(r"(?i)\b(unmatched|unresolved|blocked|failed|omitted|missing|pending)\b", outcome), "Bad QA excerpt")
        key = data["mapping"][str(i)]
        if key == "CONTEXT":
            require(item["disposition"] == "CONTEXT" and quote in plan.context and quote not in context, "Unreconciled context")
            context.add(quote)
        else:
            require(isinstance(key, str) and key in plan.locators and key not in matched
                    and quote == plan.locators[key] and item["disposition"] ==
                    ("EXCLUDED" if key in plan.out else "REQUIRED"), f"Unmatched QA obligation {i} / {quote[:80]}")
            matched.add(key)
    require(matched == plan.locators.keys() and context == plan.context.keys(),
            "Missing QA mapping " + str(sorted(plan.locators.keys() - matched)))
    return utc(survey["utc"])


def execution(data, job, record):
    from gates import ref
    entry = data["jobs"][job]
    object_keys(entry, ("provider", "run", "attempt", "target", "record"), "CI identity")
    require(all(isinstance(entry[k], str) and pin(entry[k]) for k in ("provider", "run"))
            and type(entry["attempt"]) is int and entry["attempt"] > 0 and entry["target"] == job
            and ref(record) and entry["record"] == record, "Bad CI execution or record " + job)
    return (entry["provider"].casefold(), entry["run"].casefold(), entry["attempt"], job.casefold())


def verify(plan, scope, candidate, report, rows, completed):
    from gates import read_rows, utc, RETURNED, ref
    key = field(report, "Proof")
    data = getattr(report, "envelope", None)
    if data is None:
        data = read(plan.docs, key)
    object_keys(data, "scope candidate environment plan chain runs starts jobs verdicts closures after survey mapping".split(), "proof")
    manifest = json.loads(inside(plan.docs, f"candidates/{scope}.json").read_text(encoding="utf-8-sig"),
                          object_pairs_hook=unique_object)
    require((data["scope"], data["candidate"], data["environment"]) ==
            (scope, candidate, manifest["environment"]) and candidate == "v64-" + digest(manifest),
            "Proof scope, candidate or environment mismatch")
    require((data["plan"], data["chain"]) == (plan.fingerprint, field(report, "Chain")),
            "Proof plan or dependency revision mismatch")
    events = [r for r in read_rows(report, "Human testing") if r[2] in RETURNED]
    after = None
    if events and completed > utc(events[-1][4]):
        after = utc(events[-1][4])
        require(data["after"] == digest(events[-1]), "Missing retest link to invalidation")
    elif not events:
        require(data["after"] == "-" or isinstance(data["after"], str)
                and re.fullmatch(HASH, data["after"]), "Invalid feedback link")
    sources = {r[0]: r[3] for r in rows["Sources"]}
    expected = {r[0]: [r[2], sources[r[-1]]] for r in rows["Assignments"]}
    require(data["verdicts"] == expected, "Verdict, actor or assignment disagrees with proof")
    closures = {issue: [sources[fix], sources[test]]
                for issue, _, _, fix, test in rows["Findings"]}
    require(data["closures"] == closures, "Proof must bind each issue to its fix and retest verdicts")
    object_keys(data["runs"], [r[0] for r in rows["Runs"]], "runner results")
    seen = set()
    for target, count, _, _, _, source in rows["Runs"]:
        run = data["runs"][target]
        object_keys(run, COUNTS + ["id", "record", "started", "finished", "command", "target"], target)
        require(all(type(run[x]) is int for x in COUNTS) and
                all(run[x] == (int(count) if x in {"discovered", "executed", "passed"} else 0)
                    for x in COUNTS), "Runner counts or exit contradict PASS " + target)
        require(isinstance(run["id"], str) and ref(run["id"]) and run["id"].casefold() not in seen
                and run["record"] == sources[source] and isinstance(run["command"], str)
                and run["command"].strip() and run["command"] != "-", "Invalid run identity or log " + target)
        seen.add(run["id"].casefold())
        method = next(r[1] for r in rows["Sources"] if r[0] == source)
        require(run["target"] == target and run["command"] == method == plan.commands.get(target),
                "Unapproved test target or command " + target)
        finish = utc(run["finished"])
        require(utc(run["started"]) <= finish, "Test finish before start")
        require(finish <= completed and (not after or finish > after), "Completion must follow the fresh run " + target)
    object_keys(data["starts"], [r[0] for r in rows["Jobs"]], "job starts")
    object_keys(data["jobs"], data["starts"], "CI executions")
    for job, _, end, source in rows["Jobs"]:
        execution(data, job, sources[source])
        start = utc(data["starts"][job])
        require(end == "-" or start <= utc(end), "CI finish precedes start")
    if scope == "release":
        actor = next(r[2] for r in rows["Assignments"] if r[1] == "qa")
        plan.surveys[scope] = inventory(plan, candidate, actor, data, completed)
    else:
        require(data["survey"] == "-" and data["mapping"] == {}, "Unexpected slice inventory")
    plan.proof[scope] = data


def skeleton(report):
    """Fill from actual runner output and QA records. Never infer a successful result."""
    from gates import read_rows, RETURNED
    scope = field(report, "Scope")
    events = [e for e in read_rows(report, "Human testing") if e[2] in RETURNED]
    sources = {r[0]: r[3] for r in read_rows(report, "Sources")}
    return dict(scope=scope, candidate=field(report, "Candidate"), environment="-",
                plan=field(report, "Plan"), chain=field(report, "Chain"),
                jobs={r[0]: dict(provider=None, run=None, attempt=None, target=r[0], record=sources.get(r[-1]))
                      for r in read_rows(report, "Jobs")},
                runs={r[0]: dict.fromkeys(COUNTS + ["id", "record", "started", "finished", "command", "target"])
                      for r in read_rows(report, "Runs")},
                closures={r[0]: [sources.get(r[3]), sources.get(r[4])]
                          for r in read_rows(report, "Findings")},
                starts={r[0]: None for r in read_rows(report, "Jobs")},
                verdicts={r[0]: [r[2], sources.get(r[-1])] for r in read_rows(report, "Assignments")},
                after=digest(events[-1]) if events else "-", survey="-", mapping={})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("seal", help="Save JSON from stdin and print its digest")
    sub.add_parser("template", help="Read Markdown from stdin and print an incomplete proof")
    sub.add_parser("archive", help="Retain the current report before replacement").add_argument("scope")
    issue = sub.add_parser("issue", help="Retain an issue ID before reporting or repairing it")
    for name in ("scope", "issue", "severity"):
        issue.add_argument(name)
    sub.add_parser("survey", help="Print a blank first-pass QA record with source digest")
    args = parser.parse_args()
    try:
        require(not DOCS.is_symlink(), "Linked docs root")
        if args.action == "issue":
            register(DOCS, args.scope, args.issue, args.severity)
            print("Retained", args.issue)
        elif args.action == "survey":
            print(json.dumps(dict(actor=None, candidate=None, utc=None, isolated=False,
                                  source=source_id(DOCS), items=[]), indent=2))
        elif args.action == "archive":
            print(archive(DOCS, args.scope))
        elif args.action == "template":
            import check
            import ledger
            data = skeleton(sys.stdin.read())
            scope = data["scope"]
            plan = check.Plan(DOCS)
            plan.expected(scope, data["candidate"])
            prior = ledger.index(plan).invalidated.get(scope)
            if prior:
                data["after"] = digest(prior)
            data["environment"] = json.loads(inside(DOCS, f"candidates/{scope}.json").read_text(
                encoding="utf-8-sig"), object_pairs_hook=unique_object)["environment"]
            for target, run in data["runs"].items():
                run.update(target=target, command=plan.commands.get(target))
            print(json.dumps(data, indent=2))
        else:
            print(seal(DOCS, json.load(sys.stdin, object_pairs_hook=unique_object)))
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, AttributeError) as exc:
        print("HOLD /", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
