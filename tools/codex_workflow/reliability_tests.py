"""Focused maintenance checks. All reports, people and decisions are synthetic."""
import io
import json
import re
import unittest
from unittest.mock import patch

import architecture_tests
import check
import dispatch
import gates
import integrity_tests
import proof
import selftest
import state
import test_fixtures as fx


def collect(f, text):
    packet = integrity_tests.Integrity().packet(text)
    with patch("sys.stdin", io.StringIO(json.dumps(packet))):
        return selftest.WorkflowTests.cli(f, "collect", packet["Scope"], packet["Candidate"])


class Terminal(unittest.TestCase):
    def setUp(self):
        self.f = f = selftest.WorkflowTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.plan = f.remote()
        for scope in self.plan.order:
            f.fixture_report(self.plan, scope)
        f.decision("S-01")
        self.path = f.fixture_report(self.plan, "release")
        self.good = self.path.read_text()
        self.failed = self.good.replace("| ci.e2e | PASS |", "| ci.e2e | FAIL |")
        self.failed = re.sub(r"(synthetic-ci.e2e \| fixture procedure \| )VERIFIED( \| [^|]+ \| )PASS",
                             r"\1FAILED\2FAIL", self.failed)
        self.assertIn("FAILED", self.failed)

    def cli(self, code, action="check", reason=""):
        rc, msg = self.f.cli(action, "release", self.f.ids["release"])
        self.assertEqual(rc, code, msg[:250])
        self.assertIn(reason, msg)
        return msg

    def save(self, text):
        self.path.write_text(text)
        proof.archive(self.f.docs, "release")

    def both(self, text, reason=""):
        rc, msg = collect(self.f, text)
        self.assertEqual(rc, int(bool(reason)), msg[:250])
        self.assertIn(reason, msg)
        if not reason:
            self.path.write_text(msg)
            self.cli(4)
        self.path.write_text(text)
        self.cli(1 if reason else 4, reason=reason)

    def test_archived_failure_both_paths_and_reply(self):
        self.save(self.failed)
        self.cli(1, reason="ci.e2e = FAIL")
        self.both(self.good, "Conflicting terminal CI ci.e2e")
        self.cli(1, "ready", "Conflicting terminal CI ci.e2e")
        self.f.decision("release")
        self.cli(1, reason="Conflicting terminal CI ci.e2e")

    def test_installed_only_conflict(self):
        self.path.write_text(self.failed)
        code, msg = collect(self.f, self.good)
        self.assertEqual(code, 1)
        self.assertIn("Conflicting terminal CI ci.e2e", msg)

    def test_changed_alias_cannot_hide_failure(self):
        self.save(self.failed.replace("synthetic-ci.e2e", "archived-ci-job"))
        self.path.unlink()
        self.both(self.good, "Conflicting terminal CI ci.e2e")

    def test_conflict_between_two_archives(self):
        self.save(self.failed)
        self.save(self.good)
        self.path.unlink()
        self.cli(1, reason="Conflicting terminal CI ci.e2e")

    def test_source_only_disagreement(self):
        self.save(self.failed.replace("| ci.e2e | FAIL |", "| ci.e2e | PASS |"))
        self.path.unlink()
        self.both(self.good, "Conflicting terminal CI ci.e2e")

    def test_observation_only_disagreement(self):
        self.save(self.good.replace("synthetic-ci.e2e | fixture procedure | VERIFIED",
                                    "synthetic-ci.e2e | fixture procedure | FAILED"))
        self.path.unlink()
        self.both(self.good, "Conflicting terminal CI ci.e2e")

    def test_repeated_mirrors_and_alias(self):
        self.save(self.good)
        self.save(self.good.replace("synthetic-ci.e2e", "alias-e2e"))
        self.both(self.good)
        self.f.decision("release")
        self.cli(0, reason="HUMAN_APPROVED")

    def pending(self):
        text = self.good.replace("| ci.e2e | PASS |", "| ci.e2e | PENDING |")
        text = text.replace("2026-01-01T02:00:00Z | synthetic-ci.e2e", "- | synthetic-ci.e2e")
        text = re.sub(r"(synthetic-ci.e2e \| fixture procedure .*)PASS", r"\1PENDING", text)
        self.save(text)
        self.cli(3, reason="CI PENDING")

    def test_pending_to_pass(self):
        self.pending()
        self.both(self.good)

    def test_pending_to_failure_stays_failed(self):
        self.pending()
        self.save(self.failed)
        self.cli(1, reason="ci.e2e = FAIL")
        self.both(self.good, "Conflicting terminal CI ci.e2e")

    def test_attempt_change_cannot_reuse_log(self):
        self.save(self.failed)
        key = check.field(self.good, "Proof")
        data = proof.read(self.f.docs, key)
        data["jobs"]["ci.e2e"]["attempt"] = 2
        self.path.unlink()
        self.both(self.good.replace(key, proof.seal(self.f.docs, data)), "Reused CI record")

    def test_pending_cannot_replace_completed_failure(self):
        self.save(self.failed)
        text = self.good.replace("| ci.e2e | PASS |", "| ci.e2e | PENDING |")
        text = text.replace("2026-01-01T02:00:00Z | synthetic-ci.e2e", "- | synthetic-ci.e2e")
        text = re.sub(r"(synthetic-ci.e2e \| fixture procedure .*)PASS", r"\1PENDING", text)
        self.both(text, "already completed")

    def test_new_attempt_and_distinct_logs(self):
        self.save(self.failed)
        fx.retest(self.plan, self.path, "2026-01-01T03:30:08Z")
        text = self.path.read_text()
        text = text.replace("| ci.e2e | FAIL |", "| ci.e2e | PASS |")
        text = re.sub(r"(synthetic-ci.e2e \| fixture procedure \| )FAILED( \| [^|]+ \| )FAIL",
                      r"\1VERIFIED\2PASS", text)
        self.assertIn("newlog-", text)
        key = check.field(text, "Proof")
        data = proof.read(self.f.docs, key)
        for job in data["jobs"].values():
            job.update(run="job-release", attempt=2)
        self.path.unlink()
        self.both(text.replace(key, proof.seal(self.f.docs, data)))


class Ownership(unittest.TestCase):
    def setUp(self):
        self.x = x = architecture_tests.ArchitectureTests()
        x.setUp()
        self.addCleanup(x.doCleanups)
        x.select("distributed")
        self.p = check.Plan(x.docs)
        fx.manifest(self.p, "S-00")
        self.roots = state.manifest(self.p, "S-00")["roots"]
        self.a, self.b = self.roots
        self.path = x.docs / "reports/S-00.md"
        self.writers = []

    def issue(self, repo, owned, actor="writer-second", prior=None, root=None):
        reg = state.Registry(self.p)
        t = dispatch.authorization(reg, "S-00", "implementer", "base-before", "slot-" + actor,
                                   owned, actor=actor, repo=repo, root=root or self.roots[repo],
                                   action="RETEST" if prior else "INITIAL",
                                   attempt=prior["id"][:-1] + "2" if prior else None,
                                   stamp="2025-12-31T17:30:00Z" if prior else "2025-12-31T17:00:00Z")
        reg.commit(t)
        self.writers.append(t)
        return t

    def close(self, t, changed):
        reg = state.Registry(self.p)
        reg.commit(reg.record(t["id"], self.cid, "record-" + t["actor"], t["actor"], t["base"],
                              t["repo"], t["lease"], changed, "2025-12-31T17:40:00Z"
                              if t["action"] == "RETEST" else "2025-12-31T17:20:00Z", "-"))

    def freeze(self):
        self.cid = fx.manifest(self.p, "S-00")[1]

    def report(self, include, first_base=None):
        # Generate real journal entries for the core roster, then join the extra returns.
        draft = self.p.draft("S-00", self.cid, self.x.template)
        if first_base:
            original = fx.prepare
            def prepare(plan, report):
                original(plan, report, root=first_base)
            with patch.object(fx, "prepare", prepare):
                text = fx.observations(self.p, draft)
        else:
            text = fx.observations(self.p, draft)
        reg = state.Registry(self.p)
        for t in include:
            r = reg.returns[t["id"]]
            ref = "receipt-" + t["actor"]
            row = [t["id"], "implementer", t["actor"], "build", self.cid, "AC-01",
                   t["owned"], r["changed"], "PASS", ref]
            text = text.replace("\n\n## Sources", "\n| " + " | ".join(row) + " |\n\n## Sources")
            method = "inspected edits" if r["changed"] != "-" else "no-change verified retained edits"
            src = [ref, method, "VERIFIED", r["record"], "PASS"]
            text = text.replace("\n\n## Inventory", "\n| " + " | ".join(src) + " |\n\n## Inventory")
        return fx.certify(self.p, text, "-joined")

    def both(self, text, reason=""):
        want = int(bool(reason))
        rc, msg = collect(self.x, text)
        self.assertEqual(rc, want, msg[:150])
        self.assertIn(reason, msg)
        if not want:
            self.path.write_text(msg)
            self.x.cli("check", "S-00", self.cid)
        self.path.write_text(text)
        msg = self.x.cli("check", "S-00", self.cid, code=want)
        self.assertIn(reason, msg)
        if reason:
            self.assertIn(self.b, msg)
        dep = self.x.cli("draft", "S-01", fx.manifest(self.p, "S-01")[1], code=want)
        self.assertIn("WAITING FOR S-00" if reason else "# Verification report", dep)

    def change(self, extra=None, include=True):
        root = self.x.root / self.roots[self.b]
        stray = root / "unassigned.py"
        if extra in ("edit", "delete"):
            stray.write_text("before")
        t = self.issue(self.b, "notes.py")
        (root / "notes.py").write_text("value = 9")
        if extra == "delete":
            stray.unlink()
        elif extra:
            stray.write_text("after")
        self.freeze()
        self.close(t, "notes.py")
        return self.report([t] if include else [])

    def test_D01_complete(self):
        self.both(self.change())

    def test_D02_stray_included(self):
        self.both(self.change("add"), "Unassigned or missing actual diff")

    def test_D03_stray_omitted(self):
        self.both(self.change("add", False), "Unassigned or missing actual diff")

    def test_D04_changed_return_omitted(self):
        self.both(self.change(include=False), "Missing current writer")

    def test_unassigned_edit(self):
        self.both(self.change("edit", False), "unassigned.py")

    def test_unassigned_delete(self):
        self.both(self.change("delete", False), "unassigned.py")

    def test_previous_candidate_excluded(self):
        t = self.issue(self.b, "notes.py")
        (self.x.root / self.roots[self.b] / "notes.py").write_text("old revision")
        self.freeze()
        self.close(t, "notes.py")
        (self.x.root / self.roots[self.b] / "notes.py").write_text("# disposable synthetic input\n")
        self.freeze()
        self.both(self.report([]))

    def test_no_change_omitted(self):
        t = self.issue(self.b, "notes.py")
        self.freeze()
        self.close(t, "-")
        self.both(self.report([]))

    def test_unassigned_only_no_change_receipt(self):
        t = self.issue(self.b, "notes.py")
        (self.x.root / self.roots[self.b] / "outside.py").write_text("unexpected")
        self.freeze()
        self.close(t, "-")
        self.both(self.report([]), "outside.py")

    def test_two_roots_split_add_and_delete(self):
        import shutil
        base = self.x.root / "baseline"
        left, right = (self.x.root / self.roots[k] for k in (self.a, self.b))
        shutil.copytree(left, base)
        (right / "old.py").write_text("delete")
        self.issue(self.a, "new.py", "writer-first", root="baseline")
        self.issue(self.b, "old.py")
        self.issue(self.b, "notes.py", "writer-third")
        (left / "new.py").write_text("new")
        (right / "old.py").unlink()
        (right / "notes.py").write_text("edit")
        self.freeze()
        for t in self.writers:
            self.close(t, t["owned"])
        self.both(self.report(self.writers, "baseline"))

    def test_another_writer_cannot_substitute(self):
        self.issue(self.b, "extra.py")
        self.issue(self.b, "notes.py", "writer-third")
        root = self.x.root / self.roots[self.b]
        (root / "notes.py").write_text("edit")
        (root / "extra.py").write_text("new")
        self.freeze()
        for t in self.writers:
            self.close(t, t["owned"])
        self.both(self.report(self.writers[1:]), "Missing current writer")

    def retry(self, stray=False, include=True, rebase=False):
        import shutil
        root = self.x.root / self.roots[self.b]
        shutil.copytree(root, self.x.root / "before")
        earlier = self.issue(self.b, "notes.py")
        (root / "notes.py").write_text("value = 9")
        if stray:
            (root / "hidden.py").write_text("stray")
        self.freeze()
        self.close(earlier, "notes.py")
        latest = self.issue(self.b, "notes.py", "writer-retest", earlier,
                            self.roots[self.b] if stray or rebase else "before")
        self.close(latest, "-" if stray or rebase else "notes.py")
        return self.report([latest] if include else [])

    def test_latest_changed_attempt_supersedes_prior(self):
        self.both(self.retry())

    def test_new_baseline_cannot_hide_earlier_unassigned_change(self):
        self.both(self.retry(stray=True), "hidden.py")

    def test_clean_retested_delta_and_unchanged_latest(self):
        self.both(self.retry(rebase=True))

    def test_latest_changed_attempt_missing(self):
        self.both(self.retry(include=False), "Missing current writer")


if __name__ == "__main__":
    unittest.main()
