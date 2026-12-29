"""V6.1 regressions using isolated fixtures, simulated replies and actual local file changes."""
import json
import re
from pathlib import Path
import subprocess
import sys
import unittest

import check
import graph
import graph_selftest
import selftest
import test_fixtures as fx


class Regression(unittest.TestCase):
    def setUp(self):
        self.f = selftest.WorkflowTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.docs = self.f.docs
        self.cli = self.f.cli
        self.plan = self.f.gated_slice()
        self.scope = "S-01"
        self.cid = self.f.ids[self.scope]
        self.path = self.docs / "reports/S-01.md"
        self.original = self.path.read_text()
        self.log = self.docs / "recovery.md"

    def check(self, code=1):
        actual, output = self.cli("check", self.scope, self.cid)
        self.assertEqual(actual, code, output)
        return output

    def change(self, old, new):
        self.assertIn(old, self.original)
        self.path.write_text(self.original.replace(old, new, 1))

    def test_high_flags_and_mandatory_reviewer(self):
        for flag in sorted(check.HIGH_FLAGS):
            for risk in ("LOW", "NORMAL"):
                with self.assertRaises(ValueError):
                    self.f.load(self.f.plan.replace("NORMAL | ui", f"{risk} | {flag}"))
        plan = self.f.load(self.f.plan.replace("NORMAL | ui", "HIGH | auth"))
        self.f.fixture_report(plan, "S-00")
        text = self.f.fixture_report(plan, self.scope).read_text()
        self.path.write_text(re.sub(r"^\| A-.*?\| security \|.*\n", "", text, flags=re.M))
        self.assertIn("Missing mandatory", self.check())

    def test_hold_keeps_open_request(self):
        self.f.event(self.scope, check.WAITING)
        self.original = self.path.read_text()
        self.change("tests | PASS", "tests | FAIL")
        for phrase in [self.cid, "HOLD", check.WAITING]:
            self.assertIn(phrase, self.cli("status", "--brief")[1] if phrase != self.cid else self.cli("status")[1])
        (self.docs / "reports/S-00.md").unlink()
        self.assertIn(check.WAITING, self.check())
        (self.docs / "plan.md").write_text("malformed")
        self.assertIn(check.WAITING, self.cli("status")[1])

    def test_malformed_event_unusable(self):
        self.f.event(self.scope, check.WAITING)
        self.path.write_text(self.path.read_text() + "| bad |\n")
        self.assertIn("UNKNOWN", self.check())
        self.assertEqual(self.cli("ready", self.scope, self.cid)[0], 1)

    def test_template_truncation_and_reply_forms(self):
        template = self.docs / "human-test-template.md"
        old = template.read_text()
        for invalid in ["truncated", "{{rows}}", "{{candidate}}", "{{scope}}", "{{reason}}",
                        "APPROVE", "CHANGES", "REJECT", "Failure and recovery", "## Try these steps"]:
            template.write_text("bad" if invalid == "truncated" else old.replace(invalid, ""))
            self.assertEqual(self.cli("guide", self.scope, self.cid)[0], 1, invalid)

    def test_filled_guide_and_bound_request(self):
        code, outline = self.cli("guide", self.scope, self.cid)
        self.assertEqual(code, 0)
        dest = self.docs / f"human-tests/S-01-{self.cid}.md"
        dest.parent.mkdir()
        dest.write_text(outline)
        self.assertEqual(self.cli("ready", self.scope, self.cid)[0], 1)
        dest.write_text(re.sub(r"\[.+?\]", "Run synthetic fixture", outline))
        code, binding = self.cli("ready", self.scope, self.cid)
        self.assertEqual(code, 0, binding)
        self.f.event(self.scope, check.WAITING, reference=binding.strip())
        self.f.event(self.scope, check.APPROVED)
        self.check(0)
        dest.write_text(dest.read_text().replace("Run synthetic fixture", "Different fixture"))
        self.assertIn("STALE", self.check(4))
        dest.write_text(dest.read_text().replace("AC-02", "AC-09"))
        self.check()

    def test_decision_provenance_and_order(self):
        for actor, source in [("qa", "chat:001a"), ("tester1", "other:msg1"), ("stranger", "chat:msg2")]:
            self.path.write_text(self.original)
            self.f.event(self.scope, check.WAITING)
            self.f.event(self.scope, check.APPROVED, actor=actor, reference=source)
            self.check()
        self.path.write_text(self.original)
        self.f.decision(self.scope)
        text = self.path.read_text()
        self.path.write_text(text.replace("2026-01-01T00:00:00Z", "2025-12-31T22:30:00Z"))
        self.check(1)  # changed recorded decision is a hard hold
        self.path.write_text(text.replace("2026-01-01T00:00:02Z", "2099-01-01T00:00:01Z"))
        self.check()

    def test_pending_ci_and_fresh_request(self):
        p = self.f.remote()
        for scope in p.order:
            self.f.fixture_report(p, scope)
        self.f.decision("S-01")
        self.scope = "release"
        self.cid = self.f.ids["release"]
        path = self.f.fixture_report(p, "release", **{"ci.e2e": "PENDING"})
        self.f.decision("release")
        self.check(3)
        text = path.read_text().replace("ci.e2e | PENDING", "ci.e2e | PASS")
        path.write_text(text)
        self.check()
        text = text.replace("- | synthetic-ci.e2e |", "2026-01-01T02:45:00Z | synthetic-ci.e2e |")
        text = text.replace(" | PENDING |", " | PASS |")
        path.write_text(text)
        self.check(4)
        self.f.event("release", "RECHECK_REQUIRED")
        self.assertEqual(self.cli("ready", "release", self.cid)[0], 1)
        path.write_text(path.read_text().replace("Completed = 2026-01-01T03:00:00Z", "Completed = 2026-01-01T04:00:05Z"))
        self.assertEqual(self.cli("ready", "release", self.cid)[0], 1)
        path.write_text(path.read_text().replace("Completed = 2026-01-01T04:00:05Z", "Completed = 2026-01-01T03:00:00Z"))
        fx.retest(p, path, "2026-01-01T04:00:10Z")
        self.f.decision("release")
        self.check(0)

    def test_manifest_content_and_definition_drift(self):
        self.f.decision(self.scope)
        self.check(0)
        for name in ("sample/project/notes.py", "sample/project/untracked.txt",
                     "requirements.md", "ux.md", "test-plan.md", "threat-model.md",
                     "approved-changes.md", "design.md", "contracts.md"):
            path = self.docs / name
            original = path.read_bytes() if path.exists() else None
            path.write_bytes(b"Changed definitions or inputs")
            self.check()
            if original is not None:
                path.write_bytes(original)
            else:
                path.unlink()
        self.check(0)

    def test_default_freeze_and_repository_escape(self):
        code, output = self.cli("freeze", self.scope, "--environment", "python312")
        self.assertEqual(code, 0, output)
        self.assertEqual(json.loads(output)["roots"], {"project": "."})
        for value in ("project=..", "project=/", "bad=.", "project=./missing"):
            self.assertEqual(self.cli("freeze", self.scope, "--environment", "runtime42", "--repo", value)[0], 1)
        target = self.docs / "sample/project/link"
        try:
            target.symlink_to(self.path)
        except OSError:
            self.skipTest("No symlinks")
        self.check()

    def test_invalid_manifest_types_and_duplicate_keys(self):
        path = self.docs / "candidates/S-01.json"
        data = json.loads(path.read_text())
        for value in ["HEAD", "latest", "pending", "replace-with-tested-input-id", "main", [], 33, None]:
            path.write_text(json.dumps(dict(data, environment=value)))
            self.check()
        for value in [None, [], {"project": 3}, {"project": "../tmp"}]:
            path.write_text(json.dumps(dict(data, roots=value)))
            self.check()
        path.write_text('{"duplicate":1,"duplicate":2}')
        self.check()

    def test_conflicts_unresolved_and_unsupported_observations(self):
        for old, new in [
                ("synthetic-tests", "pending"), ("synthetic-tests", "[insert evidence]"),
                ("synthetic-tests", "0 discovered / 0 executed"), ("synthetic-tests", "nosource"),
                ("VERIFIED", "QA: FAIL"), ("VERIFIED", "pending"),
                ("2 | 2 | 0 | 0", "0 | 0 | 0 | 0"), ("2 | 2 | 0 | 0", "2 | 1 | 0 | 1"),
                ("2 | 2 | 0 | 0", "2 | 2 | 1 | 0"), ("## Human testing", "| BUG-1 | HIGH | OPEN | - | - |\n\n## Human testing"),
                ("## Human testing", "QA: FAIL. Decision: HOLD.\n\n## Human testing")]:
            self.change(old, new)
            self.check()
        self.path.write_bytes(self.original.encode()[:130])
        self.check()
        self.path.write_bytes(b"\xff\x80")
        self.check()

    def test_review_timeout_conflict_wrong_role_and_coverage(self):
        line = next(l for l in self.original.splitlines() if "| qa | actor-" in l)
        for replacement in ["", "| incomplete |", line.replace("qa |", "implementer |"),
                            line.replace("| PASS |", "| FAIL |"), line.replace("| PASS |", "| TIMEOUT |"),
                            line.replace("verify", "build"), line.replace("AC-02,AC-03", "AC-02"),
                            line.replace(self.cid, "old"), line.replace("- | - |", "a.py | a.py |"),
                            line.replace("synthetic-qa", "synthetic-review")]:
            self.change(line, replacement)
            self.check()

    def test_disjoint_writers(self):
        text = self.original
        for role, name in [("implementer", "src/app.py"), ("test_engineer", "tests/app.py")]:
            line = next(l for l in text.splitlines() if f"| {role} | actor-" in l)
            text = text.replace(line, line.replace("| - | - |", f"| {name} | {name} |"))
        self.path.write_text(text)
        self.check(1)  # retroactive ownership edits
        text = fx.split(self.plan, self.path, self.original)
        self.check(4)
        for broken in [text.replace("tests/app.py", "src/app.py"), text.replace("tests/app.py", "other.py", 1)]:
            self.path.write_text(broken)
            self.check()

    def test_missing_or_bypassed_milestone(self):
        text = self.f.plan.replace("RISK_BASED", "MILESTONE").replace("NORMAL | ui", "NORMAL | ui,milestone")
        with self.assertRaises(ValueError):
            self.f.load(text)
        self.f.load(text + selftest.GROUP)
        with self.assertRaises(ValueError):
            self.f.load(text.replace("S-01 | S-00 |", "S-01 | - |") + selftest.GROUP)
        with self.assertRaisesRegex(ValueError, "bypass"):
            self.f.load(text.replace("| S-01 | S-00 |", "| S-02 | S-00 | LOW | - | - | - |\n| S-01 | S-00 |") + selftest.GROUP)

    def test_unmapped_source_and_namespace(self):
        for alias in ["ci.fake", "comp.web.tests", "contract.a", "system.e2e", "platform.verify",
                      "review", "qa", "B-99", "AC-12", "smoke"]:
            with self.assertRaises(ValueError):
                self.f.load(self.f.plan.replace("persistence |", alias + " |"))
        self.f.brief.write_text("Export required")
        with self.assertRaises(ValueError):
            self.f.load()
        self.f.brief.write_text("Start and save. Export is excluded. B-08 must be delivered.")
        with self.assertRaisesRegex(ValueError, "Unmapped"):
            self.f.load()

    def test_resume_across_snapshots_and_exhaustion(self):
        header = self.log.read_text()
        for index, action in enumerate(["WAIT", "STOPPED", "RESUME", "REPAIR", "SPECIALIST", "REDESIGN", "BLOCKED"]):
            with self.log.open("a") as stream:
                stream.write(f"| S-01 | AC-02 | issue-1 | lost-note | job-1 | tree-{index} | {action} | ref-{index} |\n")
            output = self.check()
            self.assertIn(action, output)
            self.assertEqual(self.cli("check", "S-00", self.f.ids["S-00"])[0], 0)
        self.assertIn("exhausted", output)
        saved = self.log.read_text()
        self.log.write_text(saved + "| S-01 | AC-02 | issue-1 | lost-note | job-1 | tree-8 | REPAIR | ref-8 |\n")
        self.assertIn("escalation", self.check())
        self.log.write_text(saved + "| S-01 | AC-02 | issue-1 | lost-note | job-1 | tree-8 | UNBLOCK | owner-8 |\n"
                            "| S-01 | AC-02 | issue-1 | lost-note | job-1 | tree-8 | RESOLVED | retest-8 |\n")
        self.assertFalse(fx.recovery.read(self.plan)[0])
        self.assertIn("Unregistered", self.check())  # omitted real ticket and issue
        self.log.unlink()
        self.check()
        self.log.write_text(header)
        (self.docs / "progress.md").write_text("4 failed repairs / BLOCKED")
        self.check()

    def test_large_dependency_chains_and_waves(self):
        n = 20000
        chain = {str(i): {str(i-1)} if i else set() for i in range(n)}
        self.assertEqual(check.dependency_order(chain), list(chain))
        self.assertEqual(check.dependency_order({"z": set(), "b": {"a"}, "a": set()}), ["a", "z", "b"])
        chain["0"].add(str(n-1))
        with self.assertRaises(ValueError):
            check.dependency_order(chain)


class Graph(unittest.TestCase):
    def setUp(self):
        self.f = graph_selftest.Offline()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def test_ignore_negation_policy_and_combined_limit(self):
        self.f.sync()
        with unittest.mock.patch.object(graph, "invoke", return_value="x" * 20000):
            result = self.f.cli("impact", "invoice")
        self.assertLessEqual(len(result), 6000)
        self.assertIn("Related tests", result)
        self.assertEqual(result.count("[truncated"), 2)
        path = self.f.root / ".graphifyignore"
        self.f.put(".graphifyignore", path.read_text() + "\n!secrets/fixture.py\n")
        self.f.cli("status", code=5)

    def test_duplicate_or_unknown_controls(self):
        path = self.f.root / graph.POLICY
        saved = path.read_text()
        for condition in ['"mode": "OFF",', '"typo": 22,', '"max_output_chars": 12,']:
            path.write_text("{" + condition + saved[1:])
            self.f.cli("status", code=5)
        path.write_text(saved)
        self.f.put(".graphifyrc", "query_depth=2\nquery_depth=3\nquery_budget=24\n")
        self.f.cli("status", code=5)

    def test_real_subprocess_budget_and_timeout(self):
        self.f.writer.stop()
        def invoke(program, timeout=4):
            return graph.invoke(sys.executable, self.f.root, ".", ["-c", program], timeout)
        self.assertEqual(invoke("print('fixture')"), "fixture")
        with self.assertRaises(graph.Fallback):
            invoke("print('x'*400000)")
        with self.assertRaises(subprocess.TimeoutExpired):
            invoke("import time;time.sleep(3)", 0.1)


if __name__ == "__main__":
    unittest.main()
