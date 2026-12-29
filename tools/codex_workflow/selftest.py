"""Synthetic smoke and regression tests. Run directly from any working directory."""
import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

import check
import test_fixtures as fx
from architecture_tests import ArchitectureTests  # Include v5 tests in unittest.main()


GROUP = """
## Milestones

| Checkpoint | Members |
| --- | --- |
| S-01 | S-00,S-01 |
"""


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.docs = Path(folder.name) / "docs"
        self.docs.mkdir()
        fx.setup(self.docs)
        self.plan = (check.DEFAULT_DOCS / "plan-template.md").read_text(encoding="utf-8")
        self.plan = self.plan.replace("Template = SAMPLE", "").replace("unittest discover -s tests -p test*.py", "fixture procedure").replace("owner@chat", "tester1@chat").replace("B-03 | owner", "B-03 | tester1")
        self.template = (check.DEFAULT_DOCS / "verification-template.md").read_text(encoding="utf-8")
        (self.docs / "human-test-template.md").write_bytes(
            (check.DEFAULT_DOCS / "human-test-template.md").read_bytes())
        self.brief = self.docs / "product-overview.md"
        self.brief.write_text("Start. save. Export is excluded.", encoding="utf-8")
        (self.docs / "verification-template.md").write_text(self.template, encoding="utf-8")

    def load(self, text=None):
        for quote in ("Dependent", "Independent", "View note", "New separate outcome"):
            if f"| {quote} |" in (text or self.plan) and quote not in self.brief.read_text():
                self.brief.write_text(self.brief.read_text() + " " + quote + ".")
        (self.docs / "plan.md").write_text(text or self.plan, encoding="utf-8")
        plan = check.Plan(self.docs)
        self.ids = {scope: fx.manifest(plan, scope)[1] for scope in plan.evidence}
        return plan

    def remote(self):
        return self.load(self.plan.replace("Mode = LOCAL", "Mode = RELEASE")
                         .replace("setup | smoke | -", "setup,ci-block | smoke | build-linux")
                         .replace("| - | - |\n\nList additional", "| - | e2e |\n\nList additional"))

    def sample(self, plan, scope="release", cid="fixture1", inputs="-", chain="-"):
        if cid == "fixture1":
            cid = self.ids[scope]
        elif not cid.startswith("v64-"):
            self.ids[scope] = cid = fx.manifest(plan, scope, cid)[1]
        return fx.observations(plan, plan.draft(scope, cid, self.template, inputs, chain))

    def cli(self, *args):
        if len(args) == 3 and args[2] in {"fixture1", "fixture2"} and args[1] in getattr(self, "ids", {}):
            args = (*args[:2], self.ids[args[1]])
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            code = check.main(args, self.docs)
        return code, stream.getvalue()

    def test_windows_plan_and_report(self):
        encoded = self.plan.replace("\n", "\r\n").encode("utf-8-sig")
        (self.docs / "plan.md").write_bytes(encoded)
        plan = check.Plan(self.docs)
        self.ids = {"S-00": fx.manifest(plan, "S-00")[1]}
        report = self.docs / "reports" / "S-00.md"
        report.parent.mkdir()
        report.write_bytes(self.sample(plan, "S-00").replace("\n", "\r\n").encode("utf-8-sig"))
        self.assertEqual(self.cli("check", "S-00", "fixture1")[0], 0)

    def test_local_plan_and_order(self):
        p = self.load()
        self.assertEqual(p.order, ["S-00", "S-01"])
        self.assertIn("clean-start", p.evidence["S-00"])
        self.assertTrue({"visual", "accessibility", "qa", "AC-03"} <= p.evidence["S-01"])
        self.assertNotIn("security", p.evidence["S-01"])
        self.assertEqual(self.cli("plan")[0], 0)

    def test_low_keeps_checks_and_review(self):
        p = self.load(self.plan.replace("NORMAL | ui", "LOW | -"))
        self.assertEqual(p.evidence["S-01"], check.BASE | {"AC-02", "AC-03", "persistence"})

    def test_additive_flags(self):
        p = self.load(self.plan.replace("NORMAL | ui", "LOW | ui,security,complex"))
        self.assertTrue(check.SECURITY | {"qa", "accessibility", "visual"} <= p.evidence["S-01"])

    def test_high_needs_full_review(self):
        p = self.load(self.plan.replace("NORMAL | ui", "HIGH | -"))
        self.assertTrue(check.SECURITY | {"qa", "review", "clean-start", "regression"}
                        <= p.evidence["S-01"])

    def test_final_always_includes_all_criteria_and_reviews(self):
        p = self.load()
        self.assertTrue(check.BASE | check.FINAL | check.SECURITY |
                        {"B-01", "B-02", "B-03", "AC-01", "AC-02", "AC-03", "visual"}
                        <= p.evidence["release"])
        self.assertEqual(p.check_evidence("release", self.ids["release"], self.sample(p))[0], 0)

    def test_invalid_dependencies(self):
        for dep in ["S-02", "S-01"]:
            with self.subTest(dep=dep), self.assertRaises(ValueError):
                self.load(self.plan.replace("S-01 | S-00", "S-01 | " + dep))

    def test_unmapped_slice(self):
        with self.assertRaises(ValueError):
            self.load(self.plan.replace("| AC-01 | S-00 |", "| AC-01 | S-01 |"))

    def test_conflicting_criteria_and_exclusions(self):
        for old, new in [("AC-03", "AC-01"), ("B-03", "B-01"), ("NORMAL | ui", "NORMAL | typo")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.load(self.plan.replace(old, new))

    def test_inapplicable_default(self):
        text = self.plan.replace(
            "| Check | Basis |\n| --- | --- |", "| Check | Basis |\n| --- | --- |\n| types | No type system |")
        self.assertNotIn("types", self.load(text).evidence["release"])
        with self.assertRaises(ValueError):
            self.load(text.replace("types | No", "tests | No"))
        with self.assertRaises(ValueError):
            self.load(text.replace("setup | smoke", "setup | smoke,types"))

    def test_missing_or_duplicate_acceptance_evidence(self):
        p = self.load()
        entry = "| AC-02 | PASS | synthetic-AC-02 |\n"
        for replacement in ["", entry * 2]:
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                p.check_evidence("release", self.ids["release"], self.sample(p).replace(entry, replacement))

    def test_draft_never_passes(self):
        p = self.load()
        result, text = self.cli("draft", "S-00", "fixture1")
        self.assertEqual(result, 0)
        with self.assertRaises(ValueError):
            p.check_evidence("S-00", self.ids["S-00"], text)

    def test_mandatory_checks_cannot_be_waived(self):
        p = self.load()
        for result in ["FAIL", "BLOCKED", "N/A", "PENDING", "OUT OF SCOPE", "SKIPPED"]:
            with self.subTest(result=result), self.assertRaises(ValueError):
                p.check_evidence("release", self.ids["release"], self.sample(p).replace("tests | PASS", "tests | " + result))

    def test_approved_exclusion_and_original_coverage(self):
        p = self.load()
        for old, new in [("OUT OF SCOPE", "PASS"), ("B-02 | PASS", "B-02 | OUT OF SCOPE"),
                         ("synthetic-B-03", "-"), ("overview | PASS", "overview | FAIL")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                p.check_evidence("release", self.ids["release"], self.sample(p).replace(old, new))

    def test_stale_metadata(self):
        p = self.load()
        text = self.sample(p)
        with self.assertRaises(ValueError):
            p.check_evidence("release", "fixture2", text)
        with self.assertRaises(ValueError):
            self.load(self.plan + "\nRevision 2").check_evidence("release", self.ids["release"], text)
        self.brief.write_text("Changed scope", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.load().check_evidence("release", self.ids["release"], text)

    def test_modes_and_job_requirements(self):
        for old, new in [("Mode = LOCAL", "Mode = RELEASE"), ("smoke | -", "smoke | linux"),
                         ("setup | smoke", "setup,ci-block | smoke")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.load(self.plan.replace(old, new))

    def test_ci_pending_and_precedence(self):
        p = self.remote()
        self.assertIn("ci.e2e", p.evidence["release"])
        self.assertIn("ci.build-linux", p.evidence["release"])
        full = self.sample(p)
        self.assertEqual(p.check_evidence("release", self.ids["release"], full)[0], 0)
        pending = fx.observations(p, p.draft("release", self.ids["release"], self.template), {"ci.e2e"})
        self.assertEqual(p.check_evidence("release", self.ids["release"], pending)[0], 3)
        for status in ["FAIL", "SKIPPED", "BLOCKED"]:
            with self.subTest(status=status), self.assertRaises(ValueError):
                p.check_evidence("release", self.ids["release"], pending.replace("ci.build-linux | PASS", "ci.build-linux | " + status))

    def test_ci_prerequisite(self):
        p = self.remote()
        text = fx.observations(p, p.draft("S-00", self.ids["S-00"], self.template), {"ci.build-linux"})
        code, msg = p.check_evidence("S-00", self.ids["S-00"], text)
        self.assertEqual(code, 3)
        self.assertIn("blocks dependents", msg)

    def test_read_report_from_disk(self):
        p = self.load()
        self.assertEqual(self.cli("check", "S-00", "fixture1")[0], 1)
        path = self.docs / "reports" / "S-00.md"
        path.parent.mkdir()
        path.write_text(self.sample(p, "S-00"), encoding="utf-8")
        self.assertEqual(self.cli("check", "S-00", "fixture1")[0], 0)
        self.assertEqual(self.cli("check", "S-00", "wrong")[0], 1)
        self.assertEqual(self.cli("check", "../unknown", "fixture1")[0], 1)


    def fixture_report(self, plan, scope, cid="fixture1", **kwargs):
        results = check.evaluate(plan, self.docs)
        versions = check.prerequisite_ids(plan, scope, results)
        report = self.sample(plan, scope, cid, inputs=versions, chain=check.prerequisite_chain(plan, scope, results))
        for key, status in kwargs.items():
            if status == "PENDING":
                report = report.replace(fx.times(plan, scope)[0] + " | synthetic-" + key, "- | synthetic-" + key)
                report = re.sub(r"(^\| synthetic-" + key + r" \| fixture .*?)PASS \|$", r"\1PENDING |", report, flags=re.M)
            report = report.replace(f"| {key} | PASS |", f"| {key} | {status} |")
        path = self.docs / "reports" / (scope + ".md")
        path.parent.mkdir(exist_ok=True)
        path.write_text(report, encoding="utf-8")
        return path

    def event(self, scope, decision, cid=None, actor=None, reference=None):
        fx.event(check.Plan(self.docs), scope, decision, cid, actor, reference)

    def decision(self, scope, state=check.APPROVED):
        self.event(scope, check.WAITING)
        self.event(scope, state)

    def gated_slice(self):
        plan = self.load()
        self.fixture_report(plan, "S-00")
        self.fixture_report(plan, "S-01")
        return plan

    def test_policies(self):
        for mode, expected in (("RISK_BASED", {"S-01", "release"}),
                               ("OFF", {"release"}),
                               ("EVERY_SLICE", {"S-00", "S-01", "release"}),
                               ("MILESTONE", {"S-01", "release"})):
            with self.subTest(mode=mode):
                p = self.load(self.plan.replace("RISK_BASED", mode).replace("NORMAL | ui", "NORMAL | ui,milestone") + GROUP)
                self.assertEqual(set(p.gates), expected)
        for invalid in ("MILESTONE", "NEVER", " "):
            with self.assertRaises(ValueError):
                self.load(self.plan.replace("RISK_BASED", invalid))

    def test_explicit_gate_survives_off(self):
        p = self.load(self.plan.replace("RISK_BASED", "OFF").replace("setup | smoke", "setup,human | smoke"))
        self.assertIn("S-00", p.gates)

    def test_risk_trigger_classification(self):
        for risk in ("LOW", "NORMAL"):
            with self.assertRaisesRegex(ValueError, "requires HIGH"):
                self.load(self.plan.replace("NORMAL | ui", risk + " | auth"))
        p = self.load(self.plan.replace("NORMAL | ui", "HIGH | auth"))
        self.assertIn("S-01", p.gates)
        self.assertTrue(check.SECURITY | {"review", "qa", "clean-start", "regression"} <= p.evidence["S-01"])
        for flag in ["business", "calculation", "material", "ui"]:
            p = self.load(self.plan.replace("setup | smoke", f"setup,{flag} | smoke"))
            self.assertIn("S-00", p.gates)
        self.assertIn("S-00", self.load(self.plan.replace("NORMAL | setup", "HIGH | setup")).gates)
        p = self.load(self.plan.replace("setup | smoke", "setup,journey | smoke"))
        self.assertIn("first runnable", p.gates["S-00"])
        self.assertIn("first interface", p.gates["S-01"])

    def test_open_then_approve_then_final(self):
        p = self.gated_slice()
        self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 4)
        self.assertEqual(self.cli("draft", "release", "fixture1")[0], 1)
        self.event("S-01", check.WAITING)
        self.assertIn(check.WAITING, self.cli("status")[1])
        self.event("S-01", check.APPROVED)
        self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 0)
        self.assertIn("Inputs = S-00@" + self.ids["S-00"] + ",S-01@" + self.ids["S-01"], self.cli("draft", "release", "fixture1")[1])
        self.fixture_report(p, "release")
        self.assertEqual(self.cli("check", "release", "fixture1")[0], 4)
        self.decision("release")
        self.assertEqual(self.cli("check", "release", "fixture1")[0], 0)
        self.event("S-01", "RECHECK_REQUIRED")
        self.assertEqual(self.cli("check", "release", "fixture1")[0], 1)

    def test_off_still_requires_final_acceptance(self):
        p = self.load(self.plan.replace("RISK_BASED", "OFF"))
        for scope in p.order + ["release"]:
            self.fixture_report(p, scope)
        self.assertEqual(self.cli("check", "release", "fixture1")[0], 4)

    def test_rejection_and_retest(self):
        for state in ["CHANGES_REQUESTED", "HUMAN_REJECTED"]:
            self.setUp()
            self.gated_slice()
            self.decision("S-01", state)
            self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 1)
            self.assertIn(state, self.cli("status")[1])
            self.assertEqual(self.cli("draft", "release", "fixture1")[0], 1)
            self.event("S-01", check.APPROVED)
            self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 1)

    def test_approval_needs_an_open_request(self):
        self.gated_slice()
        self.event("S-01", check.APPROVED)
        self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 1)

    def test_missing_human_evidence_or_agent_cannot_clear_gate(self):
        for user, ref in [("coordinator", "guide"), ("qa", "internal"), ("tester1", "-")]:
            self.setUp()
            self.gated_slice()
            self.event("S-01", check.WAITING)
            self.event("S-01", check.APPROVED, actor=user, reference=ref)
            self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 1)

    def test_changed_or_mismatched_candidate(self):
        self.gated_slice()
        self.event("S-01", check.WAITING)
        self.event("S-01", check.APPROVED, cid="fixture2")
        self.assertEqual(self.cli("check", "S-01", "fixture1")[0], 1)
        self.setUp()
        plan = self.gated_slice()
        self.decision("S-01")
        path = self.docs / "reports" / "S-01.md"
        old = self.ids["S-01"]
        _, cid = fx.manifest(plan, "S-01", "fixture2")
        path.write_text(path.read_text().replace("Candidate = " + old, "Candidate = " + cid))
        self.assertEqual(self.cli("check", "S-01", cid)[0], 1)
        path.write_text(path.read_text().replace("Candidate = " + cid, "Candidate = " + old))
        fx.proof.archive(self.docs, "S-01")
        self.fixture_report(plan, "S-01", "fixture2")
        self.assertEqual(self.cli("check", "S-01", cid)[0], 4)
        self.event("S-01", check.WAITING)
        self.event("S-01", check.APPROVED, reference="chat:demo:reply-new")
        self.assertEqual(self.cli("check", "S-01", cid)[0], 0)

    def test_same_candidate_cannot_transfer_human_decisions(self):
        p = self.gated_slice()
        self.decision("S-01")
        report = self.fixture_report(p, "release")
        self.decision("release")
        text = report.read_text(encoding="utf-8").replace("| release | v64-", "| S-01 | v64-")
        report.write_text(text, encoding="utf-8")
        code, message = self.cli("check", "release", "fixture1")
        self.assertEqual(code, 1)
        self.assertIn("another scope", message)

    def test_replacement_prerequisite_invalidates_report(self):
        p = self.gated_slice()
        self.decision("S-01")
        self.fixture_report(p, "S-00", cid="replacement")
        self.assertIn("RECHECK_REQUIRED", self.cli("check", "S-01", "fixture1")[1])

    def test_unrelated_work_stays_eligible(self):
        text = self.plan.replace("| S-01 | S-00 | NORMAL | ui | persistence | - |",
                            "| S-01 | S-00 | NORMAL | ui | persistence | - |\n"
                            "| S-02 | S-01 | LOW | - | - | - |\n"
                            "| S-03 | S-00 | NORMAL | - | - | - |")
        text = text.replace("| B-03 |", "| B-04 | Dependent | REQ-04 | AC-04 | S-02 |\n"
                            "| B-05 | Independent | REQ-05 | AC-05 | S-03 |\n| B-03 |", 1)
        p = self.load(text)
        self.fixture_report(p, "S-00")
        self.fixture_report(p, "S-01")
        self.event("S-01", check.WAITING)
        summary = self.cli("status")[1]
        self.assertIn("S-02 - WAITING FOR S-01", summary)
        self.assertIn("S-03 - ELIGIBLE", summary)
        self.assertEqual(self.cli("draft", "S-03", "fixture1")[0], 0)
        self.assertEqual(self.cli("draft", "S-02", "fixture2")[0], 1)

    def test_ci_and_checks_take_precedence(self):
        p = self.remote()
        self.fixture_report(p, "S-00", **{"ci.build-linux": "PENDING"})
        self.assertEqual(self.cli("check", "S-00", "fixture1")[0], 3)
        self.assertEqual(self.cli("draft", "S-01", "fixture1")[0], 1)
        self.fixture_report(p, "S-00")
        self.fixture_report(p, "S-01", tests="FAIL")
        self.assertEqual(self.cli("guide", "S-01", "fixture1")[0], 1)
        self.fixture_report(p, "S-01")
        self.decision("S-01")
        self.fixture_report(p, "release", **{"ci.e2e": "PENDING"})
        self.assertEqual(self.cli("check", "release", "fixture1")[0], 3)
        self.assertEqual(self.cli("guide", "release", "fixture1")[0], 1)

    def test_guide_is_read_only_and_milestone_includes_prior_criteria(self):
        p = self.load(self.plan.replace("RISK_BASED", "MILESTONE").replace("NORMAL | ui", "NORMAL | ui,milestone") + GROUP)
        self.fixture_report(p, "S-00")
        path = self.fixture_report(p, "S-01")
        before = path.read_bytes()
        code, text = self.cli("guide", "S-01", "fixture1")
        self.assertEqual(code, 0)
        self.assertIn("APPROVE S-01 " + self.ids["S-01"], text)
        self.assertIn("AC-01", text)
        self.assertIn("AC-03", text)
        self.assertNotIn("{{", text)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.cli("guide", "S-01", "wrong")[0], 1)


if __name__ == "__main__":
    unittest.main()
