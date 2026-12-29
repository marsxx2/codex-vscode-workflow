"""v6.3 regressions. Disposable records, synthetic decisions and no network."""
import ast
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import architecture_tests
import check
import dispatch
import gates
import graph_selftest
import inputs
import proof
import receipts
import selftest
import test_fixtures as fx


class Integrity(unittest.TestCase):
    def setUp(self):
        self.f = selftest.WorkflowTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.p = self.f.gated_slice()
        self.docs = self.f.docs
        self.a = self.docs / "reports/S-00.md"
        self.b = self.docs / "reports/S-01.md"

    def run_cli(self, code, action="check", scope="S-00", *extra):
        actual, msg = self.f.cli(action, scope, self.f.ids[scope], *extra)
        self.assertEqual(actual, code, msg)
        return msg

    def packet(self, text):
        data = receipts.packet(text)
        data["Inventory"] = gates.read_rows(text, "Inventory")
        data["Proof"] = check.field(text, "Proof")
        for key, result, source in gates.read_rows(text, "Evidence"):
            data["Checks"][key] = [result, source]
        for key, *nums, source in gates.read_rows(text, "Runs"):
            data["Checks"][key].extend(map(int, nums))
        for key, _, stamp, _ in gates.read_rows(text, "Jobs"):
            data["Checks"][key].append(stamp)
        for key, *row in gates.read_rows(text, "Sources"):
            data["Sources"][key] = row
        return data

    def collect(self, data, code=1):
        with patch("sys.stdin", io.StringIO(json.dumps(data))):
            return self.run_cli(code, "collect")

    def insert(self, text, state="OPEN", severity="HIGH"):
        refs = "- | -" if state == "OPEN" else "synthetic-implementer | synthetic-test_engineer"
        row = f"| BUG-7 | {severity} | {state} | {refs} |"
        return text.replace("\n\n## Human testing", "\n" + row + "\n\n## Human testing")

    def test_retained_issue_survives_deletion_and_regeneration(self):
        proof.register(self.docs, "S-00", "BUG-7", "HIGH")
        self.assertIn("BUG-7", self.run_cli(1))
        self.collect(self.packet(self.a.read_text()))
        original = self.a.read_text()
        self.a.unlink()
        self.assertIn("BUG-7", self.f.cli("status", "--brief")[1])
        self.assertIn("BUG-7", self.run_cli(0, "draft"))
        self.assertEqual(json.loads(self.run_cli(0, "packet"))["Findings"][0][0], "BUG-7")
        self.a.write_text(self.insert(original, "RESOLVED", "LOW"))
        self.run_cli(1)
        with self.assertRaises(ValueError):
            proof.register(self.docs, "S-01", "bug-7", "HIGH")

    def test_open_cannot_be_collected_away(self):
        clean = self.a.read_text()
        self.a.write_text(self.insert(clean))
        self.assertIn("BUG-7", self.run_cli(1))
        self.assertIn("BUG-7", self.collect(self.packet(clean)))
        self.assertIn("BUG-7", self.run_cli(0, "draft"))
        proof.archive(self.docs, "S-00")
        self.a.write_text(clean)
        self.assertIn("BUG-7", self.run_cli(1))
        self.a.write_text(self.insert(clean, "RESOLVED"))
        self.run_cli(1)

    def test_new_resolution_and_retest_manual_and_json(self):
        self.a.write_text(self.insert(self.a.read_text()))
        fx.resolve(self.p, self.a)
        text = self.a.read_text().replace("OPEN | - | -", "RESOLVED | synthetic-implementer | synthetic-test_engineer")
        text = fx.certify(self.p, text, "-retry", "2025-12-31T19:29:59Z")
        self.a.write_text(text)
        self.run_cli(0)
        self.a.unlink()
        self.a.write_text(self.collect(self.packet(text), 0))
        self.run_cli(0)
        self.a.write_text(text.replace("BUG-7", "BUG-8"))
        self.assertIn("BUG-7", self.run_cli(1))

    def test_retained_snapshot_missing_modified_or_incomplete(self):
        path = self.docs / proof.archive(self.docs, "S-00")
        original = path.read_text()
        self.run_cli(0)
        path.write_text(original + "\n")
        self.assertIn("Changed retained", self.run_cli(1))
        path.unlink()
        self.assertIn("Missing retained", self.run_cli(1))
        path.write_text(original)
        with (self.docs / "retained.txt").open("a") as log:
            log.write("S-00 abc")
        self.assertIn("Incomplete archive", self.run_cli(1))

    def test_duplicate_verdict_writer_and_retester(self):
        text = self.insert(self.a.read_text(), "RESOLVED")
        sources = {r[0]: r[3] for r in gates.read_rows(text, "Sources")}
        for key in ("review", "test_engineer", "qa"):
            updated = text.replace(sources["synthetic-" + key] + " |", sources["synthetic-implementer"] + " |")
            self.a.write_text(fx.certify(self.p, updated))
            self.assertIn("verdict", self.run_cli(1))
        self.a.write_text(text.replace("synthetic-implementer | synthetic-test_engineer", "synthetic-tests | synthetic-qa"))
        self.run_cli(1)

    def test_assignment_collision_and_cross_scope(self):
        a = self.a.read_text()
        b = self.b.read_text()
        first = gates.read_rows(a, "Assignments")[0][0]
        second = gates.read_rows(b, "Assignments")[0][0]
        self.assertNotEqual(first, second)
        self.b.write_text(fx.certify(self.p, b.replace(second, first)))
        self.assertIn("assignment", self.run_cli(1, "check", "S-01"))
        proof.archive(self.docs, "S-00")
        self.a.write_text(fx.certify(self.p, a.replace("actor-", "different-"), "-new"))
        self.assertIn("assignment", self.run_cli(1))

    def test_dispatch_ticket_limits_and_blind_qa(self):
        a = dispatch.ticket(self.p, "S-01", "implementer", "base-1", "port-1", "ui.py", actor="worker-1")
        with self.assertRaises(ValueError):
            dispatch.ticket(self.p, "S-01", "implementer", "base-1", "port-1", "ui.py", actor="worker-2")
        b = dispatch.ticket(self.p, "S-01", "implementer", "base-1", "port-2", "other.py", actor="worker-2")
        self.assertNotEqual(a["ID"], b["ID"])
        for role, owned in [("security", "-"), ("qa", "x.py"), ("implementer", "../x")]:
            with self.assertRaises(ValueError):
                dispatch.ticket(self.p, "S-01", role, self.f.ids["S-01"], "test-dir", owned)
        qa = dispatch.ticket(self.p, "release", "qa", self.f.ids["release"], "isolated", actor="blind-user")
        self.assertFalse({"ACs", "Plan", "Findings", "Checks"} & qa.keys())
        self.setUp()
        high = self.f.load(self.f.plan.replace("NORMAL | ui", "HIGH | auth"))
        self.assertEqual(dispatch.ticket(high, "S-01", "implementer", "base-1", "box", actor="worker-1")["Effort"], "high")

    def test_grouping_pins_and_criteria(self):
        text = self.f.plan.replace("| B-03 |", "| B-04 | View note | REQ-04 | AC-04 | S-02 |\n| B-03 |", 1)
        text = text.replace("NORMAL | ui | persistence | - |",
                            "LOW | - | - | - |\n| S-02 | S-00 | LOW | - | - | - |")
        text = text.replace("RISK_BASED", "OFF") + """
## Grouping

| Slice | Outcome | Owner | Paths | Environment | Rollback |
| --- | --- | --- | --- | --- | --- |
| S-01 | labels | team | p1 | py3 | revert1 |
| S-02 | labels | team | p1 | py3 | revert1 |
"""
        good = dispatch.groups(self.f.load(text))
        self.assertEqual(good[0]["keep"], ["AC-02", "AC-03", "AC-04"])
        for a, b in [("LOW | -", "NORMAL | -"), ("LOW | -", "LOW | ui"), ("OFF", "EVERY_SLICE"),
                     ("py3", "py4"), ("revert1", "revert2"), ("p1", "p2"), ("team", "team2"),
                     ("labels", "other"), ("S-02 | S-00", "S-02 | S-01")]:
            self.assertFalse(dispatch.groups(self.f.load(text.replace(a, b, 1))))

    def test_strict_summaries_and_review_dispositions(self):
        original = self.a.read_text()
        for msg in ["1 of 2 passed", "6 of 7 passed", "FAILED tests/x.py::test_x", "partial success",
                    "2 passed, 1 xfailed", "2 passed, 1 xpassed", "2 passed, 1 skipped", "2/2?"]:
            self.a.write_text(original.replace("2 passed", msg))
            self.assertIn("observation", self.run_cli(1))
        self.a.write_text(original.replace("2 passed", "2 of 2 passed, 0 xfailed, 0 errors"))
        self.run_cli(0)
        self.a.write_text(original.replace("synthetic-qa | fixture procedure | VERIFIED",
                                           "synthetic-qa | fixture procedure | changes requested"))
        self.run_cli(1)

    def test_machine_runner_totals_and_missing_proof(self):
        text = self.a.read_text()
        key = check.field(text, "Proof")
        for field in proof.COUNTS:
            data = proof.read(self.docs, key)
            data["runs"]["tests"][field] += 1
            self.a.write_text(text.replace(key, proof.seal(self.docs, data)))
            self.assertIn("Runner counts", self.run_cli(1))
        for field, value in (("failed", False), ("finished", None), ("id", "-"), ("record", "other")):
            data = proof.read(self.docs, key)
            data["runs"]["tests"][field] = value
            self.a.write_text(text.replace(key, proof.seal(self.docs, data)))
            self.run_cli(1)
        self.a.write_text(text)
        (self.docs / "proofs" / (key + ".json")).unlink()
        self.assertIn("Missing proof", self.run_cli(1))

    def test_unittest_adapter_executes_real_success_failure_skip(self):
        runner = Path(__file__).with_name("unittest_receipt.py").resolve()
        for statement, code in [("self.assertTrue(True)", 0), ("self.fail()", 1), ("self.skipTest('why')", 1)]:
            (self.docs / "test_unit.py").write_text("import unittest\nclass T(unittest.TestCase):\n def test_x(self): " + statement)
            result = subprocess.run([sys.executable, "-B", str(runner), "--record", "log-abc"],
                                    cwd=self.docs, text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
            record = json.loads(result.stdout)
            self.assertEqual((record["executed"], record["passed"], record["exit"]), (1, 1-code, code))

    def test_reserved_directories_files_permissions_and_links(self):
        root = self.docs / "sample/project"
        for name in ["node_modules", ".venv", "__pycache__", ".codex-graph"]:
            path = root / name
            path.write_text("new")
            self.run_cli(1)
            path.unlink()
            path.mkdir()
            (path / "file").write_text("ignored")
            self.run_cli(0)
            shutil.rmtree(path)
        secret = root / ".ENV"
        secret.write_text("fixture")
        self.run_cli(1)
        secret.unlink()
        if os.name == "posix":
            (root / ".venv").symlink_to(root, target_is_directory=True)
            self.run_cli(1)
            (root / ".venv").unlink()
            item = root / "notes.py"
            item.chmod(item.stat().st_mode ^ 0o100)
            self.run_cli(1)

    def test_wrong_human_for_every_decision(self):
        self.p = self.f.load(self.f.plan.replace("tester1@chat", "tester1@chat,tester2@chat"))
        for scope in self.p.order:
            self.f.fixture_report(self.p, scope)
        guide = self.run_cli(0, "guide", "S-01", "--tester", "tester1")
        dest = self.docs / "human-tests" / ("S-01-" + self.f.ids["S-01"] + ".md")
        dest.parent.mkdir()
        dest.write_text(re.sub(r"\[.+?\]", "Check fixture", guide))
        binding = self.run_cli(0, "ready", "S-01").strip()
        self.f.event("S-01", check.WAITING, reference=binding)
        original = self.b.read_text()
        for action in [check.APPROVED, "CHANGES_REQUESTED", "HUMAN_REJECTED"]:
            self.b.write_text(original)
            self.f.event("S-01", action, actor="tester2")
            self.assertIn("selected tester", self.run_cli(1, "check", "S-01"))
            self.run_cli(1, "draft", "S-01")

    def test_archived_malformed_events_and_scope(self):
        self.f.event("S-01", check.WAITING)
        self.f.event("S-01", "RECHECK_REQUIRED")
        folder = self.docs / "history"
        folder.mkdir()
        path = self.b.rename(folder / self.b.name)
        original = path.read_text()
        self.run_cli(0, "draft", "S-01")
        for before, after in [("RECHECK_REQUIRED", "MISTYPED"), ("coordinator", "qa"),
                              ("00:00:02Z", "00:00:00Z"), ("drift-log", "-"),
                              ("| S-01 | v64", "| S-00 | v64"), ("v64-", "v99-")]:
            path.write_text(original.replace(before, after))
            self.run_cli(1, "draft", "S-01")
            self.assertIn("UNKNOWN", self.f.cli("status")[1])

    def test_archive_then_fresh_retest_requires_new_decision(self):
        self.f.decision("S-01", "CHANGES_REQUESTED")
        original = self.b.read_text()
        self.b.write_text(original.replace("Completed = 2025-12-31T23:00:00Z", "Completed = 2026-01-01T00:01:00Z"))
        self.run_cli(1, "ready", "S-01")
        self.b.write_text(original)
        fx.retest(self.p, self.b)
        self.run_cli(0, "ready", "S-01")
        self.run_cli(1, "check", "S-01")
        self.f.decision("S-01")
        self.run_cli(0, "check", "S-01")

    def test_retest_requires_proof_and_archive(self):
        self.f.decision("S-01", "HUMAN_REJECTED")
        fx.retest(self.p, self.b)
        text = self.b.read_text()
        key = check.field(text, "Proof")
        for field, val in [("environment", "wrong"), ("after", "-"), ("candidate", "stale")]:
            data = proof.read(self.docs, key)
            data[field] = val
            self.b.write_text(text.replace(key, proof.seal(self.docs, data)))
            self.run_cli(1, "ready", "S-01")
        self.b.write_text(text)
        shutil.rmtree(self.docs / "history")
        self.run_cli(1, "ready", "S-01")

    def test_dependent_and_independent_ci(self):
        baseline = self.f.plan.replace("Mode = LOCAL", "Mode = RELEASE").replace("persistence | -", "persistence | preview")
        for order, code in [("", 1), ("S-01:ci.preview", 1), ("-", 0)]:
            self.setUp()
            extra = "\n## CI order\n\n| Job | Needs |\n| --- | --- |\n| ci.preview | " + order + " |\n" if order else ""
            p = self.f.load(baseline + extra)
            for scope in p.order:
                self.f.fixture_report(p, scope)
            self.b.write_text(self.b.read_text().replace("2025-12-31T22:00:00Z", "2026-01-01T02:30:00Z"))
            self.f.decision("S-01")
            final = self.f.fixture_report(p, "release")
            self.f.decision("release")
            self.run_cli(code, "check", "release")
            if order == "-":
                self.b.write_text(self.b.read_text().replace("02:30:00Z", "02:35:00Z"))
                self.assertIn("dependency verification changed", self.run_cli(1, "check", "release"))
            final.unlink()

    def test_qa_inventory_independence_and_unmatched(self):
        self.f.decision("S-01")
        path = self.f.fixture_report(self.p, "release")
        original = path.read_text()
        key = check.field(original, "Proof")
        self.run_cli(4, "check", "release")
        for defect in ("extra", "partial", "isolated", "actor", "source", "mapped"):
            data = proof.read(self.docs, key)
            survey = proof.read(self.docs, data["survey"])
            if defect == "extra":
                survey["items"].append(dict(quote="save", outcome="additional obligation"))
            elif defect == "partial":
                survey["items"].pop()
            elif defect == "mapped":
                data["mapping"]["0"] = "UNMATCHED"
            else:
                survey[defect] = False
            data["survey"] = proof.seal(self.docs, survey)
            path.write_text(original.replace(key, proof.seal(self.docs, data)))
            self.run_cli(1, "check", "release")

    def test_partial_source_and_context(self):
        self.f.brief.write_text("Start. Please save and also restore on restart. Export is excluded.")
        p = self.f.load()
        self.assertEqual(p.unanchored, [1])
        self.f.decision("S-01")
        self.f.fixture_report(p, "release")
        self.assertIn("Unmatched source", self.run_cli(1, "check", "release"))
        self.f.brief.write_text("Start and save. Export is excluded.\nProject title")
        p = self.f.load(self.f.plan + "\n## Context\n\n| Excerpt | Basis |\n| --- | --- |\n| Project title | Title only, no behavior |\n")
        self.assertFalse(p.unanchored)

    def test_policy_diagnostics(self):
        for line in ["mode = RELEASE", "   Mode = LOCAL", "HumanTesting: OFF", "  Architecture SINGLE_APP",
                     "TESTERS = someone@ticket", "platformengineer=OFF", "PlatformEngineer = ="]:
            (self.docs / "plan.md").write_text(self.f.plan + "\n" + line)
            rc, message = self.f.cli("plan")
            self.assertEqual(rc, 1)
            self.assertIn("lines", message)

    def test_corrupt_json_no_output_record(self):
        for data in ['{"a":1,"a":2}', '[', 'null', '[]', '{"Proof":false}']:
            with patch("sys.stdin", io.StringIO(data)):
                self.assertNotIn("# Verification report", self.run_cli(1, "collect"))

    def test_json_optimistic_concurrency(self):
        data = self.packet(self.a.read_text())
        original = receipts.collect
        def race(*args):
            report = original(*args)
            self.b.write_text(self.b.read_text() + "\n")
            return report
        with patch.object(receipts, "collect", side_effect=race):
            self.assertIn("changed", self.collect(data))

    def test_graph_linked_controls_fall_back(self):
        f = graph_selftest.Offline()
        f.setUp()
        self.addCleanup(f.doCleanups)
        if os.name == "posix":
            path = f.root / ".graphifyrc"
            target = path.rename(f.root / "other")
            path.symlink_to(target)
            f.sync(5)
            self.assertFalse(f.calls)

    def test_full_other_profiles(self):
        for example, before, after in [("multi-app", "MULTI_APP", "MODULAR_MONOLITH"),
                                       ("distributed", "DISTRIBUTED", "MICROSERVICES")]:
            f = architecture_tests.ArchitectureTests()
            f.setUp()
            self.addCleanup(f.doCleanups)
            if example == "distributed":
                f.select(example)
            f.replace(before, after)
            for scope in check.Plan(f.docs).order + ["release"]:
                _, candidate = f.report(scope)
                f.cli("check", scope, candidate)

    def test_edit_during_ready_never_emits_digest(self):
        path = self.docs / "recovery.md"
        gui = self.run_cli(0, "guide", "S-01")
        guide = self.docs / "human-tests" / ("S-01-" + self.f.ids["S-01"] + ".md")
        guide.parent.mkdir()
        guide.write_text(re.sub(r"\[.+?\]", "Test fixture", gui))
        original = gates.readiness
        def mutate(*args):
            value = original(*args)
            path.write_text(path.read_text() + "\n")
            return value
        with patch.object(gates, "readiness", side_effect=mutate):
            self.assertIn("Records changed", self.run_cli(1, "ready", "S-01"))

    def test_proof_cannot_assert_undocumented_resolution(self):
        self.a.write_text(self.insert(self.a.read_text(), "RESOLVED"))
        self.assertIn("Proof must bind", self.run_cli(1))
        self.a.write_text(fx.certify(self.p, self.a.read_text()))
        self.run_cli(1)  # Two old references cannot close a new issue.
        self.setUp()
        self.a.write_text(self.insert(self.a.read_text()))
        fx.resolve(self.p, self.a)
        self.run_cli(0)

    def test_context_pressure_keeps_first_pass_small(self):
        old = self.p
        first = dispatch.ticket(old, "release", "qa", self.f.ids["release"], "private-copy1", actor="qa-1")
        self.f.brief.write_text(self.f.brief.read_text() + "\n" + "Follow-up obligation. " * 2500)
        p = self.f.load()
        second = dispatch.ticket(p, "release", "qa", self.f.ids["release"], "private-copy2", actor="qa-2")
        self.assertEqual(len(json.dumps(first)), len(json.dumps(second)))
        self.assertEqual(p.unanchored, [2])

    def test_python39_grammar(self):
        for path in Path(__file__).parent.glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
