"""Run trusted tests from an isolated product root and emit a machine receipt."""
import argparse
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from uuid import uuid4


class Result(unittest.TextTestResult):
    """Count successful parent methods directly. Subtest diagnostics are separate."""
    passed = 0

    def addSuccess(self, test):
        self.passed += 1
        super().addSuccess(test)


def stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", required=True)
    p.add_argument("--start", default=".")
    p.add_argument("--pattern", default="test*.py")
    p.add_argument("--target", default="tests")
    args = p.parse_args()
    # Match python -m unittest discover even for an absolute adapter script path.
    sys.path.insert(0, os.getcwd())
    started = stamp()
    tests = unittest.defaultTestLoader.discover(args.start, pattern=args.pattern)
    n = tests.countTestCases()
    r = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(tests)
    ok = n == r.testsRun == r.passed > 0 and r.wasSuccessful() and not (r.skipped or r.expectedFailures)
    print(json.dumps(dict(id="run-" + uuid4().hex, record=args.record, target=args.target,
                          command=f"unittest discover -s {args.start} -p {args.pattern}",
                          started=started, finished=stamp(), exit=int(not ok),
                          discovered=n, executed=r.testsRun, passed=r.passed,
                          failed=len(r.failures), errors=len(r.errors), skipped=len(r.skipped),
                          xfail=len(r.expectedFailures), xpass=len(r.unexpectedSuccesses))))
    return int(not ok)


if __name__ == "__main__":
    sys.exit(main())
