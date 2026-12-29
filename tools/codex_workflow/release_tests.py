"""v6.2 acceptance cases. Every human, CI event and assignment is synthetic."""
import io
import json
import os
import re
import unittest
from unittest.mock import patch

import check
import gates
import inputs
import selftest
import test_fixtures as fx


class Release(unittest.TestCase):
    def setUp(self):
        self.f = selftest.WorkflowTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.d = self.f.docs
        self.p = self.f.gated_slice()
        self.path = self.d / "reports/S-01.md"
        self.cid = self.f.ids["S-01"]

    def run_for(self, scope="S-01", code=1, action="check", *args):
        status, text = self.f.cli(action, scope, self.f.ids[scope], *args)
        self.assertEqual(code, status, text)
        return text

    def edit(self, before, after, path=None):
        path = path or self.path
        text = path.read_text()
        self.assertIn(before, text)
        path.write_text(text.replace(before, after))

    def release(self):
        self.f.decision("S-01")
        report = self.f.fixture_report(self.p, "release")
        self.f.decision("release")
        self.run_for("release", 0)
        return report

    def test_prefix_and_inline_heading(self):
        for prefix, method in (("ci.review-log", "fixture procedure"),
                               ("synthetic-review", "see ## Human testing note")):
            self.setUp()
            self.f.fixture_report(self.p, "S-01")
            self.edit("synthetic-review", prefix)
            self.edit("synthetic-AC-02 | fixture procedure", "synthetic-AC-02 | " + method)
            self.f.decision("S-01")
            self.run_for(code=0)
            self.edit(prefix + " | fixture procedure", prefix + " | changed procedure")
            self.assertIn("STALE", self.run_for(code=4))

    def test_shared_nonblocking_source_stays_bound(self):
        text = self.f.plan.replace("Mode = LOCAL", "Mode = RELEASE").replace("persistence | -", "persistence | ui-job")
        p = self.f.load(text)
        for scope in p.order:
            self.f.fixture_report(p, scope)
        data = re.sub(r"^\| synthetic-ci.ui-job \| fixture .*\n", "", self.path.read_text(), flags=re.M)
        self.path.write_text(data.replace("synthetic-ci.ui-job", "synthetic-tests"))
        key = check.field(data, "Proof")
        body = fx.proof.read(self.d, key)
        body["jobs"]["ci.ui-job"]["record"] = body["runs"]["tests"]["record"]
        self.edit(key, fx.proof.seal(self.d, body))
        self.f.decision("S-01")
        self.run_for(code=0)
        self.edit("synthetic-tests | fixture procedure", "synthetic-tests | new method")
        self.run_for(code=1)  # method must also match the pinned runner

    def test_nonblocking_transition_and_failure(self):
        p = self.f.load(self.f.plan.replace("Mode = LOCAL", "Mode = RELEASE")
                        .replace("persistence | -", "persistence | ui-job"))
        self.f.fixture_report(p, "S-00")
        self.f.fixture_report(p, "S-01", **{"ci.ui-job": "PENDING"})
        self.f.decision("S-01")
        self.run_for(code=3)
        self.run_for("release", 1, "draft")
        self.edit(" | PENDING |", " | PASS |")
        self.edit("| - | synthetic-ci.ui-job |", "| 2026-01-01T01:00:00Z | synthetic-ci.ui-job |")
        self.edit("synthetic-ci.ui-job | fixture procedure", "synthetic-ci.ui-job | confirmed run")
        self.run_for(code=0)
        self.run_for("release", 0, "draft")
        self.edit("ci.ui-job | PASS", "ci.ui-job | FAIL")
        self.run_for()

    def test_reply_unique_across_project_and_namespace(self):
        self.f.decision("S-01")
        final = self.f.fixture_report(self.p, "release")
        self.f.event("release", check.WAITING)
        self.f.event("release", check.APPROVED, reference="chat:other:reply-S-01-1")
        self.run_for("release", 0)
        self.edit("chat:other:", "chat:demo:", final)
        self.assertIn("Reused human", self.run_for("release"))

    def test_archive_mirror_and_reused_response(self):
        self.f.decision("S-01")
        (self.d / "history").mkdir()
        old = self.d / "history/earlier.md"
        old.write_bytes(self.path.read_bytes())
        self.run_for(code=0)
        self.edit("00:00:02Z", "00:00:04Z", old)
        self.assertIn("Reused human", self.run_for())

    def test_archived_pending_decision(self):
        self.f.event("S-01", check.WAITING)
        (self.d / "history").mkdir()
        self.path.rename(self.d / "history/old.md")
        self.assertIn(check.WAITING, self.f.cli("status", "--brief")[1])
        self.run_for(action="draft")

    def test_historical_reply_reserved_across_upgrade(self):
        self.f.decision("S-01")
        (self.d / "history").mkdir()
        text = self.path.read_text().replace("v64-", "v61-").replace("ready-v4-tester1-", "ready-")
        text = text.replace("chat:demo:", "chat:")
        text = re.sub(r"## Sources.*?## Findings",
                      "## Sources\n| ID | Method | Observed | Record |\n| --- | --- | --- | --- |\n"
                      "| source-1 | earlier | historical | earlier-42 |\n\n## Findings", text, flags=re.S)
        (self.d / "history/S-01.md").write_text(text)
        self.assertIn("Reused human decision", self.run_for())

    def test_second_issue_cannot_reuse_replacement_budget(self):
        self.append("WAIT STOPPED REPLACE RESOLVED")
        self.append("WAIT STOPPED REPLACE", cause="unrelated", issue="new-issue")
        self.assertIn("reuse an interrupted assignment", self.run_for())

    def test_legacy_approval_cannot_transfer(self):
        self.f.decision("S-01")
        self.edit("ready-v4-", "ready-")
        self.run_for()
        self.edit("v64-", "v61-")
        self.run_for()
        self.run_for(action="draft")

    def test_predecessor_approval_must_precede_release(self):
        final = self.release()
        self.edit("2026-01-01T03:00:00Z", "2026-01-01T00:00:02Z", final)
        self.assertIn("must follow", self.run_for("release"))

    def test_equal_prerequisite_times_and_bad_utc(self):
        data = self.path.read_text()
        for value in [fx.times(self.p, "S-00")[1], "2025-02-30T12:00:00Z", "2025-12-31", "2099-01-01T00:00:00Z"]:
            self.path.write_text(data.replace(fx.times(self.p, "S-01")[1], value))
            self.run_for()

    def test_release_actor_and_verdict_reuse(self):
        final = self.release()
        original = final.read_text()
        for other in ("actor-A-2", "actor-A-3", "COORDINATOR"):
            final.write_text(original.replace("actor-release-A-2", other))
            self.run_for("release")
        self.assertIn("assignment", self.run_for("release"))

    def test_distinct_judgments_shared_log(self):
        for label in ("review", "qa"):
            self.edit("synthetic-" + label + " | fixture procedure", "synthetic-" + label + " | shared-run-42")
        self.run_for(code=4)
        sources = {r[0]: r[3] for r in gates.read_rows(self.path.read_text(), "Sources")}
        self.edit(sources["synthetic-qa"] + " |", sources["synthetic-review"] + " |")
        self.assertIn("verdict", self.run_for())

    def test_collapsed_verdict(self):
        text = re.sub(r"^\| synthetic-qa \| fixture .*\n", "", self.path.read_text(), flags=re.M)
        self.path.write_text(text.replace("synthetic-qa", "synthetic-review"))
        self.assertIn("separate verdict", self.run_for())

    def test_orphan_normal_and_brief(self):
        self.f.event("S-01", check.WAITING)
        self.edit("S-01", "S-02", self.d / "plan.md")
        for args in [(), ("--brief",)]:
            msg = self.f.cli("status", *args)[1]
            self.assertIn("ORPHAN reports/S-01.md", msg)
            self.assertIn(check.WAITING, msg)

    def test_waiting_wrong_candidate_and_unknown(self):
        self.f.event("S-01", check.WAITING)
        self.edit(self.cid + " | " + check.WAITING, self.f.ids["S-00"] + " | " + check.WAITING)
        self.run_for(action="draft")
        self.assertIn(check.WAITING, self.f.cli("status", "--brief")[1])
        self.edit("Candidate = ", "Missing = ")
        self.run_for(action="draft")

    def test_revoke_keeps_history_in_draft(self):
        self.f.decision("S-01")
        self.run_for(action="draft")
        self.f.event("S-01", "RECHECK_REQUIRED")
        draft = self.run_for("S-01", 0, "draft")
        self.assertEqual(gates.read_rows(draft, "Human testing"), gates.read_rows(self.path.read_text(), "Human testing"))

    def test_structured_source_and_counts(self):
        original = self.path.read_text()
        for message, expected in [("2 passed, 0 failed, 0 skipped", 4), ("2 failures", 1),
                                  ("errors: 2", 1), ("3 passed", 1), ("2 passed, 1 skipped", 1)]:
            self.path.write_text(original.replace("synthetic-tests | fixture procedure | 2 passed",
                                                  "synthetic-tests | fixture procedure | " + message))
            self.run_for(code=expected)
        self.path.write_text(re.sub(r"(synthetic-qa \| fixture .*?)PASS", r"\1FAIL", original))
        self.assertIn("typed outcome", self.run_for())

    def append(self, actions, cause="cache-drift", ticket="dispatch-2", issue="iss-7"):
        log = self.d / "recovery.md"
        number = len(log.read_text().splitlines())
        with log.open("a") as stream:
            for i, action in enumerate(actions.split(), number):
                stream.write(f"| S-01 | AC-02 | {issue} | {cause} | {ticket} | rev-{i} | {action} | ref-{i} |\n")

    def test_interrupted_replacement_limit(self):
        self.append("WAIT")
        self.run_for(action="draft")
        self.append("STOPPED REPLACE WAIT STOPPED BLOCKED")
        self.assertIn("replacements 1/1", self.run_for())
        self.append("UNBLOCK RESOLVED")
        self.assertFalse(fx.recovery.read(self.p)[0])
        self.assertIn("Unregistered", self.run_for())
        self.append("WAIT STOPPED REPLACE")
        self.assertIn("changed condition", self.run_for())

    def test_no_replacement_before_stop(self):
        self.append("WAIT REPLACE")
        self.assertIn("stopped-writer", self.run_for())

    def test_normalized_cause_and_immutable_ticket(self):
        self.append("REPAIR SPECIALIST REDESIGN RESOLVED")
        self.append("REPAIR", "Cache_Drift")
        self.assertIn("exhausted", self.run_for())
        self.edit("| Cache_Drift | dispatch-2", "| Cache_Drift | new-ticket", self.d / "recovery.md")
        self.assertIn("original assignment", self.run_for())

    def test_select_tester_and_reject_other_authorized_actor(self):
        self.p = self.f.load(self.f.plan.replace("tester1@chat", "tester1@chat,tester2@ticket"))
        for scope in self.p.order:
            self.f.fixture_report(self.p, scope)
        self.run_for(action="guide")
        guide = self.run_for("S-01", 0, "guide", "--tester", "tester2")
        self.assertIn("## Reply as tester2 via ticket", guide)
        guide = re.sub(r"\[.+?\]", "Synthetic test", guide)
        path = self.d / f"human-tests/S-01-{self.cid}.md"
        path.parent.mkdir()
        path.write_text(guide.replace("via ticket", "via chat"))
        self.run_for(action="ready")
        path.write_text(guide)
        binding = self.run_for("S-01", 0, "ready").strip()
        self.f.event("S-01", check.WAITING, reference=binding)
        self.f.event("S-01", check.APPROVED, reference="chat:demo:message-3")
        self.assertIn("selected tester", self.run_for())

    def test_legacy_plan_without_tester_inspect_only(self):
        text = re.sub(r"^\| B-03 .*\n", "", self.f.plan, flags=re.M)
        text = re.sub(r"## Exclusions.*?## Release", "## Release", text, flags=re.S)
        (self.d / "plan.md").write_text(text.replace("Testers = tester1@chat", ""))
        self.assertEqual(self.f.cli("plan")[0], 0)
        self.assertIn("Testers before freeze", self.f.cli("freeze", "S-01", "--environment", "py312")[1])

    def test_coverage_quotes_inventory_and_exclusion(self):
        final = self.release()
        self.edit("B-01 | actor-release-A-2", "B-01 | wrong-actor", final)
        self.assertIn("inventory", self.run_for("release"))
        self.edit("Export is excluded.", "Export is mandatory.", self.f.brief)
        self.edit("OUT: Export is excluded.", "OUT: Export is mandatory.", self.d / "plan.md")
        self.assertEqual(self.f.cli("plan")[0], 1)
        self.f.brief.write_text("Start and save. Export is excluded. Undo is mandatory.")
        (self.d / "plan.md").write_text(self.f.plan)
        self.assertIn("unanchored", self.f.cli("plan")[1])

    def test_transitive_environment_rebound(self):
        text = self.f.plan.replace("RISK_BASED", "OFF").replace(
            "| persistence | - |", "| persistence | - |\n| S-02 | S-01 | LOW | - | - | - |").replace(
            "| B-03 |", "| B-04 | View note | REQ-04 | AC-04 | S-02 |\n| B-03 |", 1)
        p = self.f.load(text)
        for scope in p.order:
            self.f.fixture_report(p, scope)
        self.run_for("S-02", 0)
        self.f.fixture_report(p, "S-00", cid="newruntime")
        self.f.fixture_report(p, "S-01")
        self.assertIn("dependency verification changed", self.run_for("S-02"))
        self.f.fixture_report(p, "S-02")
        self.run_for("S-02", 0)

    def test_must_account_for_no_edit_writer(self):
        self.edit("no-change fixture verification", "fixture procedure")
        self.assertIn("no-change contribution", self.run_for())

    def test_platform_receipt_link(self):
        p = self.f.load(self.f.plan.replace("setup | smoke", "setup,platform | smoke")
                        .replace("PlatformEngineer = AUTO", "PlatformEngineer = ON"))
        path = self.f.fixture_report(p, "S-00")
        self.run_for("S-00", 0)
        self.edit("| platform.engineer | PASS | synthetic-platform.engineer |",
                  "| platform.engineer | PASS | synthetic-tests |", path)
        self.assertIn("Unlinked platform", self.run_for("S-00"))

    def test_collect_roundtrip_and_bad_returns(self):
        packet = json.loads(self.run_for("S-01", 0, "packet"))
        data = self.path.read_text()
        packet["Proof"] = check.field(data, "Proof")
        packet["Completed"] = check.field(data, "Completed")
        for key, result, source in gates.read_rows(data, "Evidence"):
            packet["Checks"][key] = [result, source]
        packet["Checks"]["tests"].extend([2, 2, 0, 0])
        for source, *details in gates.read_rows(data, "Sources"):
            packet["Sources"][source] = details
        for obj, row in zip(packet["Assignments"], gates.read_rows(data, "Assignments")):
            obj.update(zip(gates.HEADERS["Assignments"].split(), row))
        with patch("sys.stdin", io.StringIO(json.dumps(packet))):
            result = self.run_for("S-01", 0, "collect")
        self.assertEqual(self.path.read_text(), data)
        for title in gates.HEADERS:
            self.assertEqual(gates.read_rows(result, title), gates.read_rows(data, title))
        for key, val in [("Checks", {}), ("Sources", []), ("Assignments", [{}]), ("Scope", "S-00"),
                         ("Completed", "bad\n## Human testing"), ("Candidate", "fake"), ("Chain", "-")]:
            with patch("sys.stdin", io.StringIO(json.dumps({**packet, key: val}))):
                self.run_for(action="collect")
        packet["Checks"]["tests"][-1] = True
        with patch("sys.stdin", io.StringIO(json.dumps(packet))):
            self.run_for(action="collect")

    def test_scan_detects_mutation_during_operation(self):
        root = self.d / "sample/project"
        for action in ("add", "edit", "rename"):
            scan = inputs.Scan()
            scan.observe(root)
            src = root / "notes.py"
            if action == "add":
                (root / "untracked").write_text("extra")
            elif action == "edit":
                st = src.stat()
                src.write_bytes(b"x" * st.st_size)
                os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns))
            else:
                src.rename(root / "moved.py")
            with self.assertRaises(ValueError):
                scan.finish()

    def test_hash_once_per_command_and_strict_mode(self):
        with patch.object(inputs, "inventory", wraps=inputs.inventory) as scan:
            self.run_for(code=4)
            self.run_for(code=4)
            if os.name == "posix" and os.environ.get("CODEX_WORKFLOW_REHASH") != "1":
                self.assertEqual(sum(not c.kwargs.get("metadata_only") for c in scan.call_args_list), 2)
            with patch.dict(os.environ, CODEX_WORKFLOW_REHASH="1"):
                scan.reset_mock()
                self.run_for(code=4)
                self.assertEqual(sum(not c.kwargs.get("metadata_only") for c in scan.call_args_list), 2)


if __name__ == "__main__":
    unittest.main()
