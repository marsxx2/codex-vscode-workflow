"""Optional, read-only JSON to Markdown bridge for checked assignment returns."""
import re

import gates
from workflow_records import field, require


def packet(draft):
    data = {k: field(draft, k) for k in ("Scope", "Candidate", "Plan", "Chain", "Completed")}
    data.update(Proof="-", Checks={}, Assignments=[], Sources={},
                Findings=gates.read_rows(draft, "Findings"), Inventory=[])
    for key, _, _ in gates.read_rows(draft, "Evidence"):
        data["Checks"][key] = ["BLOCKED", "-"]
    for row in gates.read_rows(draft, "Assignments"):
        data["Assignments"].append(dict(zip(gates.HEADERS["Assignments"].split(), row)))
    return data


def cell(value):
    require(isinstance(value, str) and value == value.strip() and value and "|" not in value
            and len(value.splitlines()) == 1 and not re.search(r"[\x00-\x1f]", value), "Invalid receipt cell")
    return value


def values(row, count):
    require(type(row) is list and len(row) == count, "Wrong receipt row length")
    return [cell(x) for x in row]


def collect(plan, draft, data, cache):
    """No inference of success. Only duplicate computed references, never observations."""
    expected = packet(draft)
    require(type(data) is dict and data.keys() == expected.keys(), "Missing or extra packet field")
    for key in ("Scope", "Candidate", "Plan", "Chain"):
        require(data[key] == expected[key], "Stale receipt " + key)
    scope, candidate = data["Scope"], data["Candidate"]
    require(type(data["Findings"]) is list, "Expected Findings array")
    required = {(r[0], r[1]) for r in expected["Findings"]}
    received = [values(row, 5) for row in data["Findings"]]
    require(required <= {(r[0], r[1]) for r in received},
            "Missing retained findings " + str(sorted(required - {(r[0], r[1]) for r in received})))
    rows = {k: [] for k in gates.HEADERS}
    checks = data["Checks"]
    require(type(checks) is dict and checks.keys() == expected["Checks"].keys(), "Incomplete check set")
    for name, payload in sorted(checks.items()):
        require(type(payload) is list and len(payload) >= 2, "Missing result or source")
        result, source = values(payload[:2], 2)
        rows["Evidence"].append([name, result, source])
        extra = payload[2:]
        if name in gates.test_keys({name}):
            require(len(extra) == 4 and all(type(n) is int and n >= 0 for n in extra), "Expected four run counts")
            rows["Runs"].append([name, *map(str, extra), source])
        elif name.startswith("ci."):
            rows["Jobs"].append([name, candidate, *values(extra, 1), source])
        else:
            require(not extra, "Unexpected fields for " + name)
    require(type(data["Assignments"]) is list and type(data["Sources"]) is dict, "Invalid receipt collection")
    fields = gates.HEADERS["Assignments"].split()
    for receipt in data["Assignments"]:
        require(type(receipt) is dict and receipt.keys() == set(fields), "Bad assignment return")
        rows["Assignments"].append([cell(receipt[k]) for k in fields])
    for key, fields in sorted(data["Sources"].items()):
        rows["Sources"].append([cell(key), *values(fields, 4)])
    for name in ("Findings", "Inventory"):
        require(type(data[name]) is list, "Expected list for " + name)
        rows[name] = [values(row, len(gates.HEADERS[name].split())) for row in data[name]]
    rows["Human testing"] = gates.read_rows(draft, "Human testing")
    lines = [draft.split("\n## Evidence\n")[0].replace("Completed = -", "Completed = " + cell(data["Completed"]))]
    lines[0] = lines[0].replace("Proof = -", "Proof = " + cell(data["Proof"]))
    for name, header in gates.HEADERS.items():
        lines.extend(["## " + name, "", "| " + " | ".join(header.split()) + " |", "| " + "--- | " * len(header.split())])
        lines[-1] = lines[-1].rstrip()
        lines.extend("| " + " | ".join(row) + " |" for row in rows[name])
        lines.append("")
    report = "\n".join(lines)
    # The importer calls the same full index + evaluator as direct Markdown.
    # Do not independently grant clearance to this unvalidated rendering.
    return report
