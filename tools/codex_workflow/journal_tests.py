"""Offline transitions, budget, authorization and recovery controls."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import check
import dispatch
import gates
import inputs
import integrity_tests
import proof
import selftest
import state
import test_fixtures as fx


class Journal(unittest.TestCase):
    def setUp(self):
        self.f = selftest.WorkflowTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.d = self.f.docs
        self.p = self.f.load(self.f.plan.replace("NORMAL | setup", "LOW | setup"))
        self.path = self.f.fixture_report(self.p, "S-00")
        self.cid = self.f.ids["S-00"]
        self.root = "docs/sample/project"
        self.start = "2025-12-31T20:00:00Z"

    def result(self, expected, action="check"):
        code, message = self.f.cli(action, "S-00", self.cid)
        self.assertEqual(code, expected, message)
        return message

    def issue(self):
        self.path.write_text(integrity_tests.Integrity().insert(self.path.read_text()))
        fx.triage(self.p, self.path)
        proof.archive(self.d, "S-00")

    def ticket(self, actor="writer-x", owned="notes.py", lease="lease-x", **args):
        return dispatch.ticket(self.p, "S-00", "implementer", "revision-1", lease, actor=actor,
                               root=self.root, owned=owned, **args)

    def test_disjoint_leases_cap_and_overlap(self):
        a = self.ticket()
        for path, lease in [("other", "lease-x"), ("NOTES.py", "lease-2"), ("notes.py/a", "lease-2")]:
            with self.assertRaises(ValueError):
                self.ticket("other", path, lease)
        b = self.ticket("second", "other", "lease-y")
        self.assertNotEqual(a["ID"], b["ID"])
        self.ticket("third", "tests.py", "lease-z")
        with self.assertRaisesRegex(ValueError, "Three open"):
            self.ticket("fourth", "four.py", "lease-4")
        self.assertIn("ACTIVE", self.result(1))

    def test_return_matches_actor_base_repo_lease_and_diff(self):
        key = self.ticket()["ID"]
        args = [key, self.cid, "receipt-01", "writer-x", "revision-1", "project", "lease-x", "-"]
        for i, value in ((3, "other"), (4, "revision-2"), (5, "foreign"), (6, "lease-y"), (7, "notes.py")):
            broken = args.copy()
            broken[i] = value
            r = state.Registry(self.p)
            with self.assertRaises((ValueError, KeyError)):
                r.commit(r.record(*broken))
        r = state.Registry(self.p)
        event = r.record(*args)
        r.commit(event)
        with self.assertRaisesRegex(ValueError, "closed"):
            state.Registry(self.p).commit(event)

    def test_stopped_resume_restart_and_second_replacement(self):
        t = fx.interruption(self.p, twice=True)
        self.assertTrue(t["id"].endswith(".3"))
        self.assertEqual(t["effort"], "configured")
        self.result(0)
        with self.assertRaises(ValueError):
            self.ticket(attempt=t["id"][:-1] + "4", action="REPLACE")

    def test_escalation_across_three_failed_repairs(self):
        self.issue()
        for i, action in enumerate(["REPAIR", "SPECIALIST", "REDESIGN"]):
            ticket = self.ticket(action=action, issue="BUG-7", stamp=fx.shift(self.start, i*10))
            self.assertEqual(ticket["Effort"], "high" if i == 2 else "configured")
            state.Registry(self.p).commit(dict(op="fail", id=ticket["ID"], issue="BUG-7", scope="S-00",
                                              record="proof-" + str(i), utc=fx.shift(self.start, i*10+1)))
        self.assertEqual(state.Registry(self.p).count["BUG-7"], 3)
        for action in ["REPAIR", "REDESIGN", "SPECIALIST"]:
            with self.assertRaisesRegex(ValueError, "exhausted"):
                self.ticket(action=action, issue="BUG-7")
        self.result(1)

    def test_real_change_and_issue_specific_retest(self):
        self.issue()
        text = self.path.read_text()
        original = self.d / "sample/project"
        base = self.d / "base"
        shutil.copytree(original, base)
        (original / "notes.py").write_text("quantity = 4\n")
        self.cid = fx.manifest(self.p, "S-00")[1]
        text = text.replace(self.f.ids["S-00"], self.cid).replace("log-", "changed-log-")
        text = text.replace("actor-", "updated-").replace("OPEN | - | -",
                             "RESOLVED | synthetic-implementer | synthetic-test_engineer")
        text = re.sub(r"(A-S-00-[a-f0-9]{32})\.1 ", r"\1.2 ", text)
        # A repair with a changed file list requires new authorization.
        writer = next(r for r in gates.read_rows(text, "Assignments") if r[1] == "implementer")
        new = writer.copy()
        new[0] = "A-S-00-" + dispatch.uuid4().hex + ".1"
        new[6] = new[7] = "notes.py"
        text = text.replace(" | ".join(writer), " | ".join(new))
        text = text.replace("synthetic-implementer | no-change fixture verification",
                            "synthetic-implementer | corrected quantity")
        text = text.replace(check.field(text, "Completed"), self.start)
        fx.prepare(self.p, text, retry=True, issue="BUG-7", root="docs/base", action="REPAIR")
        valid = fx.certify(self.p, text, "-fix", fx.shift(self.start, -1))
        self.path.write_text(valid)
        self.result(0)
        for offset in [-8, -7, -6]:
            data = proof.read(self.d, check.field(valid, "Proof"))
            data["runs"]["tests"]["started"] = fx.shift(self.start, offset)
            self.path.write_text(valid.replace(check.field(valid, "Proof"), proof.seal(self.d, data)))
            if offset == -6:
                self.result(0)
            else:
                self.assertIn("fresh independent", self.result(1))

    def test_explain_no_change(self):
        self.issue()
        for reason in ("", "PASS", "verified"):
            with self.assertRaises(ValueError):
                self.ticket(owned="-", issue="BUG-7", action="NO_CHANGE", reason=reason)

    def test_missing_tail_and_safe_resume(self):
        self.result(0)
        folder = self.d / "state"
        file = sorted(folder.glob("*.json"))[-1]
        raw = file.read_bytes()
        file.unlink()
        self.result(1)
        file.write_bytes(raw)
        self.result(0)
        (folder / "HEAD").write_text(json.loads(raw)["previous"] + "\n")
        self.result(1)
        state.Registry(self.p, resume=True)
        self.result(0)
        file.write_bytes(raw.replace(b"record", b"reCord"))
        self.assertIn("Broken journal chain", self.result(1))

    def test_cross_candidate_ci_and_positive_parallel_jobs(self):
        p = self.f.remote()
        for scope in p.order:
            self.f.fixture_report(p, scope)
        self.f.decision("S-01")
        final = self.f.fixture_report(p, "release")
        self.assertEqual(self.f.cli("check", "release", self.f.ids["release"])[0], 4)
        key = check.field(final.read_text(), "Proof")
        data = proof.read(self.d, key)
        parent = proof.read(self.d, check.field(self.path.read_text(), "Proof"))
        data["jobs"]["ci.build-linux"]["run"] = parent["jobs"]["ci.build-linux"]["run"]
        final.write_text(final.read_text().replace(key, proof.seal(self.d, data)))
        code, msg = self.f.cli("check", "release", self.f.ids["release"])
        self.assertEqual(code, 1)
        self.assertIn("CI run reused", msg)

    def test_decision_loss_survives_report_regeneration(self):
        self.f.fixture_report(self.p, "S-01")
        self.f.decision("S-01", "HUMAN_REJECTED")
        path = self.d / "reports/S-01.md"
        path.unlink()
        rc, msg = self.f.cli("draft", "S-01", self.f.ids["S-01"])
        self.assertEqual(rc, 1, msg)
        self.assertIn("HUMAN_REJECTED", self.f.cli("status")[1])

    def test_adapter_import_and_multi_subtests(self):
        root = self.d / "product"
        tests = root / "tests"
        tests.mkdir(parents=True)
        (root / "libexample.py").write_text("constant=42")
        suite = tests / "test_sub.py"
        script = Path(__file__).with_name("unittest_receipt.py").resolve()
        for expected in [0, 1]:
            suite.write_text("import unittest, libexample\nclass Test(unittest.TestCase):\n"
                             " def test_good(self): self.assertEqual(libexample.constant,42)\n"
                             " def test_many(self):\n  for i in range(3):\n"
                             f"   with self.subTest(i=i): self.assertFalse({expected})\n")
            r = subprocess.run([sys.executable, "-B", str(script), "--start", "tests", "--record", "test-log"],
                               capture_output=True, text=True, cwd=root)
            obj = json.loads(r.stdout)
            self.assertEqual((r.returncode, obj["executed"], obj["passed"], obj["failed"]),
                             (expected, 2, 2-expected, 3*expected))


if __name__ == "__main__":
    unittest.main()
