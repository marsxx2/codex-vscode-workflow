"""Cross-stage regressions. Nothing here contacts a real CI provider or tester."""
import io
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch
import check
import dispatch
import gates
import inputs
import proof
import selftest
import test_fixtures as fx
import integrity_tests


class Cycle(unittest.TestCase):
    def setUp(self):
        self.f = f = selftest.WorkflowTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.p = f.remote()
        for s in self.p.order:
            f.fixture_report(self.p, s)
        f.decision("S-01")
        self.path = f.fixture_report(self.p, "release")

    def check(self, code, scope="release", op="check"):
        rc, msg = self.f.cli(op, scope, self.f.ids[scope])
        self.assertEqual(rc, code, msg)
        return msg

    def change(self, fn, s="release"):
        path = self.f.docs / "reports" / (s + ".md")
        text = path.read_text()
        key = check.field(text, "Proof")
        data = proof.read(self.f.docs, key)
        fn(data)
        path.write_text(text.replace(key, proof.seal(self.f.docs, data)))

    def test_qa_must_follow_tests_both_paths(self):
        def change(data):
            survey = proof.read(self.f.docs, data["survey"])
            survey["utc"] = data["runs"]["tests"]["finished"]
            data["survey"] = proof.seal(self.f.docs, survey)
        self.check(4)
        self.change(change)
        self.check(1)
        payload = integrity_tests.Integrity().packet(self.path.read_text())
        self.path.unlink()
        with patch("sys.stdin", io.StringIO(json.dumps(payload))):
            self.check(1, op="collect")

    def test_one_late_one_stale_ci(self):
        self.f.decision("release", "CHANGES_REQUESTED")
        fx.retest(self.p, self.path, "2026-01-01T04:00:10Z")
        self.check(0, op="ready")
        self.change(lambda x: x["starts"].update({"ci.e2e": "2026-01-01T04:00:02Z"}))
        self.check(1, op="ready")

    def test_coordinated_command_relabel(self):
        self.change(lambda x: x["runs"]["tests"].update(command="wrong suite"))
        self.path.write_text(self.path.read_text().replace("synthetic-tests | fixture procedure",
                                                          "synthetic-tests | wrong suite"))
        self.check(1)

    def test_unmatched_survey_is_not_a_disposition(self):
        def change(data):
            survey = proof.read(self.f.docs, data["survey"])
            survey["items"][0]["outcome"] = "UNMATCHED"
            data["survey"] = proof.seal(self.f.docs, survey)
        self.change(change)
        self.check(1)

    def test_issue_cannot_close_with_preexisting_verdicts(self):
        proof.register(self.f.docs, "S-00", "BUG-7", "HIGH")
        path = self.f.docs / "reports/S-00.md"
        path.write_text(fx.certify(self.p, integrity_tests.Integrity().insert(path.read_text(), "RESOLVED")))
        self.check(1, "S-00")

    def test_forged_ticket(self):
        row = gates.read_rows(self.path.read_text(), "Assignments")[0]
        text = self.path.read_text().replace(row[0], row[0][:-1] + "99")
        self.path.write_text(fx.certify(self.p, text))
        self.check(1)

    def test_unregistered_recovery(self):
        with (self.f.docs / "recovery.md").open("a") as stream:
            for i, action in enumerate(["REPAIR", "RESOLVED"]):
                stream.write(f"| S-00 | AC-01 | unlisted | cause | fake | rev-1 | {action} | log-{i} |\n")
        self.check(1, "S-00")


if __name__ == "__main__":
    unittest.main()
