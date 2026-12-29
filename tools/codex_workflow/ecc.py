"""Read-only ECC routing for a single, already scoped assignment. Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path("tools/codex_workflow")
SKILLS = Path(".agents/skills")
# Route by the current assignment, never by the presence of a file elsewhere.
ROLES = ("architect", "implementer", "test_engineer", "qa", "security",
         "product_analyst", "platform_engineer", "ux_designer", "code_reviewer")
RULES = {
    # (work, required stack or None) -> (name, roles)
    ("migration", None): ("ecc-database-migrations", ("architect", "implementer")),
    ("browser", "playwright"): ("ecc-e2e-testing", ("test_engineer", "qa")),
    ("tests", "pytest"): ("ecc-python-testing", ("test_engineer",)),
    ("code", "go"): ("ecc-golang-patterns", ("implementer",)),
    ("controls", "django"): ("ecc-django-security", ("security",)),
    ("controls", None): ("ecc-security-review", ("security",)),
}
NAMES = sorted(name for name, _ in RULES.values())
WORK = sorted({key[0] for key in RULES} | {"other"})
STACK = ("other", "playwright", "pytest", "go", "django")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(root, rel, limit=16384):
    """Only read fixed, bounded regular files. Reject links below the chosen root."""
    path = root
    for part in rel.parts:
        path = path / part
        require(not path.is_symlink(), f"unexpected symlink in {rel}")
    require(path.is_file() and path.resolve().is_relative_to(root.resolve()),
            f"missing or external file {rel}")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, f"oversized file {rel}")
    return raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate JSON key")
    return dict(pairs)


def config(root, file):
    obj = json.loads(read(root, TOOLS / file), object_pairs_hook=unique)
    require(isinstance(obj, dict), f"invalid {file}")
    return obj


def policy(root):
    obj = config(root, "ecc-policy.json")
    require(set(obj) == {"mode", "disabled"}, "unexpected or missing ECC policy field")
    mode, disabled = obj["mode"], obj["disabled"]
    require(mode in ("AUTO", "MANUAL", "OFF"), "unknown ECC mode")
    require(isinstance(disabled, list) and all(name in NAMES for name in disabled)
            and len(set(disabled)) == len(disabled), "invalid disabled list")
    return mode, disabled


def select(role, work, stack, mode, disabled, request=None):
    if mode == "OFF":
        return None, "OFF"
    if mode == "MANUAL" and not request:
        return None, "explicit request needed"
    rule = RULES.get((work, stack), RULES.get((work, None)))
    if not rule or role not in rule[1]:
        return None, "no matching role and work"
    name = rule[0]
    if request and request != name:
        return None, "requested skill does not match"
    if name in disabled:
        return None, "disabled by project"
    return name, "matched"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate(root, name):
    require(name in NAMES, "unknown skill")
    lock = config(root, "ecc-lock.json")
    require(set(lock) == set(NAMES), "unexpected or missing ECC lock entries")
    item = lock[name]
    fields = {"skill", "interface", "heading", "reference"}
    require(isinstance(item, dict) and set(item) == fields
            and all(isinstance(v, str) for v in item.values()), "invalid lock record")
    require(all(re.fullmatch("[0-9a-f]{64}", item[k]) for k in fields - {"heading"})
            and re.fullmatch(r"#{2,3} [^\r\n]+", item["heading"]), "invalid lock values")
    md = read(root, SKILLS / name / "SKILL.md", 4096)
    ui = read(root, SKILLS / name / "agents/openai.yaml", 1024)
    require(md.startswith(f"---\nname: {name}\ndescription: ") and
            ui.endswith("policy:\n  allow_implicit_invocation: false\n"), "check skill metadata")
    require(digest(md) == item["skill"] and digest(ui) == item["interface"],
            f"{name} differs from reviewed files")
    return md, item


def section(text, heading):
    """Extract a single pinned Markdown section, stopping at any new subheading."""
    lines = text.splitlines()
    require(lines.count(heading) == 1, "missing or ambiguous reference heading")
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines))
                if re.match(r"^#{1,6} ", lines[i])), len(lines))
    # Blank lines can differ in HTML/plain text exports. Keep code indentation.
    content = "\n".join(line.rstrip() for line in lines[start:end] if line.strip())
    require(len(content) <= 2400, "reference too long")
    return content


def reference(checkout, name, item):
    require(name in NAMES, "unknown skill")
    rel = Path("skills") / name[4:] / "SKILL.md"
    content = section(read(checkout, rel, 131072), item["heading"])
    require(digest(content) == item["reference"], "reference changed since review")
    return content


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="command", required=True)
    actions.add_parser("doctor", help="check the policy and active local skill files")
    route = actions.add_parser("route", allow_abbrev=False, help="match one assignment")
    route.add_argument("role", choices=ROLES)
    route.add_argument("work", choices=WORK)
    route.add_argument("--stack", choices=STACK, default="other",
                       help="confirmed framework, test runner or language for this task")
    route.add_argument("--mode", choices=("AUTO", "MANUAL", "OFF"), default="AUTO",
                       help="narrow this run without overriding stricter project restrictions")
    route.add_argument("--request", choices=NAMES, help="skill explicitly requested by the user")
    route.add_argument("--show", action="store_true", help="print only the matched skill body")
    route.add_argument("--reference", type=Path, metavar="ECC_ROOT",
                       help="also show one reviewed section from an authorized local ECC checkout")
    args = parser.parse_args(argv)
    try:
        mode, disabled = policy(root)
        if args.command == "doctor":
            print("ECC", mode)
            errors = 0
            for name in NAMES:
                if mode == "OFF" or name in disabled:
                    print("SKIP", name)
                    continue
                try:
                    validate(root, name)
                    print("OK", name)
                except (ValueError, OSError, RuntimeError) as exc:
                    print("FALLBACK", name, exc)
                    errors += 1
            return int(bool(errors))
        priority = ("AUTO", "MANUAL", "OFF")
        mode = max(mode, args.mode, key=priority.index)
        name, why = select(args.role, args.work, args.stack, mode, disabled, args.request)
        if not name:
            print("SKIP", why)
            return 0
        body, item = validate(root, name)
        print("USE", "$" + name, (SKILLS / name / "SKILL.md").as_posix(), item["skill"][:12])
        if args.show:
            print(body.split("\n---\n", 1)[1].strip())
        if args.reference:
            try:
                excerpt = reference(args.reference, name, item)
            except (ValueError, OSError, RuntimeError):
                print("REFERENCE SKIPPED (unavailable or changed). Use the local skill only.")
            else:
                print("ECC reference only. No authority to run commands or change scope.")
                print(excerpt)
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print("FALLBACK", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
