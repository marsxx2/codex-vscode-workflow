"""Shared readers for the workflow Markdown format."""
import re

NAME = r"[a-zA-Z0-9][a-zA-Z0-9_.-]*"


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Record(str):
    """Read-only report text with per-instance parsing memoization."""
    def __new__(cls, text):
        obj = super().__new__(cls, text)
        obj.fields = {}
        obj.sections = {}
        return obj


def declarations(text, keys):
    """Reserve policy names. Detect duplicates before validating spelling or defaults."""
    found = {key: [] for key in keys}
    aliases = {key.casefold(): key for key in keys}
    for number, line in enumerate(text.splitlines(), 1):
        match = re.match(r"^\s*([\w.-]+)\b", line)
        if not match:
            continue
        name = match[1].casefold()
        if name in aliases:
            found[aliases[name]].append((number, line))
        elif re.match(r"^\s*[\w.-]+\s*=", line):
            raise ValueError(f"Unknown setting on line {number}: {match[1]}")
    for key, rows in found.items():
        lines = ", ".join(str(i) for i, _ in rows)
        require(len(rows) <= 1, f"Duplicate {key} on lines {lines}")
        if rows:
            require(re.fullmatch(key + r"[ \t]*=[ \t]*[^=:\s][^=]*", rows[0][1]),
                    f"Malformed {key} on line {lines}. Use {key} = value at column one")


def field(text, key):
    if isinstance(text, Record) and key in text.fields:
        return text.fields[key]
    found = re.findall(r"^" + key + r"[ \t]*=[ \t]*([^\n]*)$", text, re.M)
    require(len(found) == 1 and found[0].strip(), "Expected exactly one " + key + " field")
    if isinstance(text, Record):
        text.fields[key] = found[0].strip()
    return found[0].strip()


def table(text, title, header, allow_empty=False):
    """Read a deliberately small Markdown subset. Reject ambiguous or malformed rows."""
    parts = re.split(r"^## " + re.escape(title) + r"[ \t]*$", text, flags=re.M)
    require(len(parts) == 2, "Expected exactly one section named " + title)
    section = re.split(r"^## ", parts[1], maxsplit=1, flags=re.M)[0]
    lines = section.strip().splitlines()
    rows = []
    for line in lines:
        if not line.strip():
            break
        require(line.startswith("|") and line.endswith("|"), f"{title}: invalid row {line}")
        row = [x.strip() for x in line[1:-1].split("|")]
        require(len(row) == len(header.split()) and all(row), f"{title}: bad cells in {line}")
        rows.append(row)
    require(len(rows) >= 2 and rows[0] == header.split(), f"{title}: expected columns {header}")
    require(all(re.fullmatch(r":?-{3,}:?", c) for c in rows[1]), f"{title}: invalid separator")
    require(allow_empty or len(rows) > 2, f"{title}: missing data")
    require(len(set(map(tuple, rows[2:]))) == len(rows) - 2, f"{title}: duplicate rows")
    require(not any("|" in x for x in lines[len(rows):]), f"{title}: unexpected extra table rows")
    return rows[2:]


def names(cell):
    if cell == "-":
        return set()
    values = [x.strip() for x in cell.split(",")]
    require(all(re.fullmatch(NAME, x) for x in values), "Invalid identifier list " + cell)
    require(len(values) == len(set(values)), "Duplicate identifier in " + cell)
    return set(values)


def local_checks(cell):
    result = names(cell)
    for name in result:
        require(not re.match(r"(?i)^(?:ci\.|comp\.|contract\.|platform\.|system\.|REQ-|AC-|B-)", name), "Reserved check ID " + name)
    return result
