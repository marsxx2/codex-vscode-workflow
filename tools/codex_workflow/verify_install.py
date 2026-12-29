"""Check a local workflow installation using the bundled examples, without Codex."""
import argparse
import contextlib
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
SUITES = (
    "selftest",  # also imports ArchitectureTests
    "regression_tests",
    "release_tests",
    "graph_selftest.Offline",  # never run the optional external Graphify CLI
    "ecc_selftest",
    "integrity_tests",
    "cycle_tests",
    "journal_tests",
    "reliability_tests",
)


def validate():
    import check
    import dispatch
    import ecc
    import graph

    for name in ("AGENTS.md", ".codex/config.toml", "docs/product-overview.md",
                 "docs/plan-template.md", "docs/verification-template.md",
                 "docs/human-test-template.md", "docs/recovery-template.md",
                 "docs/retained-template.txt", "docs/workflow/design.md",
                 "docs/workflow/build.md", "docs/workflow/verify.md"):
        if not (ROOT / name).is_file():
            raise ValueError(f"Missing {name}. Extract the complete ZIP and keep hidden folders.")
    for name in (".codex/config.toml", *(f".codex/agents/{r}.toml" for r in ecc.ROLES)):
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        if sys.version_info >= (3, 11):
            import tomllib
            try:
                data = tomllib.loads(text)
            except tomllib.TOMLDecodeError as exc:
                raise ValueError(f"Invalid {name} ({exc})") from exc
            if path.stem in ecc.ROLES and (data.get("name") != path.stem or
                    not data.get("description") or not data.get("developer_instructions")):
                raise ValueError(f"Check the role name, description and instructions in {name}")
    print(f"OK  Found the workflow and {len(ecc.ROLES)} role files.")
    if sys.version_info < (3, 11):
        print("NOTE  TOML syntax checks require Python 3.11 or newer.")
    if ecc.main(["doctor"]):
        raise ValueError("Check the ECC policy and restore any missing or changed skill files.")
    for example in ("multi-app", "distributed"):
        for action, expected in (("plan", "release / Human gate final product"),
                                 ("status", "S-00 - ELIGIBLE")):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                result = check.main(["--example", example, action])
            if result or expected not in stream.getvalue() or "HOLD /" in stream.getvalue():
                raise ValueError(f"Check {example} {action}.\n{stream.getvalue()}")
        print(f"OK  {example} example plan and status.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="also run the offline test suites")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        print("Install Python 3.9 or later. Python 3.12 or 3.13 is recommended.", file=sys.stderr)
        return 1
    try:
        validate()
    except (ImportError, OSError, SyntaxError, ValueError) as exc:
        print(f"Check failed. {exc}", file=sys.stderr)
        return 1
    if args.full:
        print("Running offline tests in temporary folders...", flush=True)
        suite = unittest.defaultTestLoader.loadTestsFromNames(SUITES)
        result = unittest.TextTestRunner().run(suite)
        if not result.wasSuccessful() or result.skipped or not result.testsRun:
            for case, reason in result.skipped:
                print(f"Skipped {case} ({reason})", file=sys.stderr)
            print("Offline tests incomplete. Review the output above.", file=sys.stderr)
            return 1
    print("Local checks passed. Codex access and your product have not been tested.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
