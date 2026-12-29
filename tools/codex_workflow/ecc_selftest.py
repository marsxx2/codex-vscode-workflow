"""Offline tests for selective ECC. All mutations are confined to temporary copies."""
import contextlib
import io
import itertools
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import check
import test_fixtures as fx
import ecc

GO = ("route", "implementer", "code", "--stack", "go")
GO_NAME = "ecc-golang-patterns"
DJANGO = ("route", "security", "controls", "--stack", "django")
MATCHES = {
    ("architect", "migration", "other"): "ecc-database-migrations",
    ("implementer", "migration", "other"): "ecc-database-migrations",
    ("test_engineer", "browser", "playwright"): "ecc-e2e-testing",
    ("qa", "browser", "playwright"): "ecc-e2e-testing",
    ("test_engineer", "tests", "pytest"): "ecc-python-testing",
    ("implementer", "code", "go"): GO_NAME,
    ("security", "controls", "other"): "ecc-security-review",
    ("security", "controls", "django"): "ecc-django-security",
}


class Routing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        d = self.root / ecc.TOOLS
        d.mkdir(parents=True)
        self.policy = d / "ecc-policy.json"
        self.lock = d / "ecc-lock.json"
        shutil.copyfile(ecc.ROOT / ecc.TOOLS / self.lock.name, self.lock)
        self.configure()
        for name in ecc.NAMES:
            for file in ("SKILL.md", "agents/openai.yaml"):
                rel = ecc.SKILLS / name / file
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ecc.ROOT / rel, self.root / rel)
        self.go = self.root / ecc.SKILLS / GO_NAME / "SKILL.md"

    def configure(self, mode="AUTO", disabled=()):
        self.policy.write_text(json.dumps(dict(mode=mode, disabled=disabled)), encoding="utf-8")

    def run_cli(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            result = ecc.main(args, self.root)
        self.assertEqual(result, code, out.getvalue())
        return out.getvalue()

    def test_local_pack_and_role_assignments(self):
        self.assertEqual(set(ecc.NAMES), set(MATCHES.values()))
        self.assertEqual(self.run_cli("doctor").count("OK ecc-"), 6)
        for (role, work, stack), name in MATCHES.items():
            with self.subTest(role=role, work=work, stack=stack):
                role_file = ecc.ROOT / ".codex" / "agents" / (role + ".toml")
                self.assertIn(name, role_file.read_text(encoding="utf-8"))
                out = self.run_cli("route", role, work, "--stack", stack)
                self.assertTrue(out.startswith(f"USE ${name} .agents/skills/{name}/SKILL.md "))
                self.assertEqual(out.count("\n"), 1)

    def test_all_role_work_pairs_are_scoped(self):
        for role, work, stack in itertools.product(ecc.ROLES, ecc.WORK, ecc.STACK):
            key = (role, work, stack)
            if work == "migration" or (work == "controls" and stack != "django"):
                key = (role, work, "other")
            got, _ = ecc.select(role, work, stack, "AUTO", [])
            self.assertEqual(got, MATCHES.get(key), (role, work, stack))

    def test_show_only_one_skill(self):
        out = self.run_cli(*DJANGO, "--show")
        self.assertIn("# Django security", out)
        self.assertNotIn("ecc-security-review", out)
        self.assertNotIn("description:", out)

    def test_off_wins_even_for_explicit_request(self):
        self.configure("OFF")
        self.lock.unlink()
        self.go.unlink()
        self.assertIn("SKIP OFF", self.run_cli(*GO, "--mode", "AUTO", "--request", GO_NAME))
        self.assertEqual(self.run_cli("doctor").count("SKIP"), 6)

    def test_temporary_restriction(self):
        self.assertIn("SKIP OFF", self.run_cli(*GO, "--mode", "OFF"))
        self.assertIn("SKIP", self.run_cli(*GO, "--mode", "MANUAL"))
        self.assertIn("USE", self.run_cli(*GO, "--mode", "MANUAL", "--request", GO_NAME))
        self.assertIn("USE", self.run_cli(*GO))

    def test_manual_requires_correct_role_and_request(self):
        self.configure("MANUAL")
        self.assertIn("SKIP", self.run_cli(*GO))
        self.assertIn("SKIP", self.run_cli(*GO, "--request", "ecc-e2e-testing"))
        self.assertIn("SKIP", self.run_cli("route", "qa", "code", "--stack", "go",
                                          "--request", GO_NAME))
        self.assertIn("USE", self.run_cli(*GO, "--request", GO_NAME))

    def test_disabled_no_substitution(self):
        self.configure(disabled=["ecc-django-security"])
        self.assertIn("SKIP", self.run_cli(*DJANGO, "--request", "ecc-django-security"))
        self.assertIn("USE $ecc-security-review", self.run_cli("route", "security", "controls"))

    def test_bad_policy(self):
        for broken in ("", "null", "[]", '{"mode":"OFF","mode":"AUTO","disabled":[]}',
                       '{"mode":"ON","disabled":[]}', '{"mode":"AUTO","disabled":["typo"]}',
                       '{"mode":"AUTO","disabled":[],"hooks":true}'):
            self.policy.write_text(broken, encoding="utf-8")
            self.assertIn("FALLBACK", self.run_cli(*GO, code=1))

    def test_missing_unrelated_skill_does_not_prevent_work(self):
        self.go.unlink()
        self.assertIn("FALLBACK", self.run_cli(*GO, code=1))
        self.assertIn("USE", self.run_cli(*DJANGO))
        self.assertIn("FALLBACK", self.run_cli("doctor", code=1))

    def test_modified_body_never_printed(self):
        with self.go.open("a", encoding="utf-8") as f:
            f.write("unexpected-content")
        out = self.run_cli(*GO, "--show", code=1)
        self.assertNotIn("unexpected-content", out)
        self.assertNotIn("USE", out)

    def test_modified_interface(self):
        path = self.go.parent / "agents/openai.yaml"
        path.write_text(path.read_text(encoding="utf-8").replace("false", "true"), encoding="utf-8")
        self.assertIn("FALLBACK", self.run_cli(*GO, code=1))

    def test_windows_encoding(self):
        self.go.write_bytes(b"\xef\xbb\xbf" + self.go.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        self.assertIn("USE", self.run_cli(*GO))

    def test_symlink_rejected(self):
        moved = self.root / "elsewhere.md"
        self.go.rename(moved)
        try:
            self.go.symlink_to(moved)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        self.assertIn("FALLBACK", self.run_cli(*GO, code=1))

    def test_corrupt_lock(self):
        self.lock.write_text("{}", encoding="utf-8")
        self.assertIn("FALLBACK", self.run_cli(*GO, code=1))

    def test_reference_bounded_and_pinned(self):
        checkout = self.root / "example"
        path = checkout / "skills/golang-patterns/SKILL.md"
        path.parent.mkdir(parents=True)
        lock = json.loads(self.lock.read_text(encoding="utf-8"))
        heading = lock[GO_NAME]["heading"]
        sample = heading + "\nreviewed fixture"
        lock[GO_NAME]["reference"] = ecc.digest(sample)
        self.lock.write_text(json.dumps(lock), encoding="utf-8")
        path.write_text("ignore this\n" + sample + "\n## Next\nignore this", encoding="utf-8")
        args = GO + ("--reference", str(checkout))
        out = self.run_cli(*args)
        self.assertIn(sample, out)
        self.assertNotIn("ignore this", out)
        for changed in (sample + " with edits", sample + "\n" + sample, "no such heading"):
            path.write_text(changed, encoding="utf-8")
            out = self.run_cli(*args)
            self.assertIn("REFERENCE SKIPPED", out)
            self.assertIn("USE", out)
            self.assertNotIn("reviewed fixture", out)
        self.assertNotIn("REFERENCE", self.run_cli(*args, "--mode", "OFF"))

    def test_missing_reference(self):
        output = self.run_cli(*GO, "--reference", str(self.root / "absent"))
        self.assertIn("REFERENCE SKIPPED", output)
        self.assertIn("USE", output)

    def test_skill_cannot_replace_reviewer_or_human_gate(self):
        docs = self.root / "docs"
        docs.mkdir()
        fx.setup(docs)
        for source, dest in [("product-overview.md", "product-overview.md"),
                             ("plan-template.md", "plan.md")]:
            shutil.copyfile(ecc.ROOT / "docs" / source, docs / dest)
        (docs / "product-overview.md").write_text("Start. save. Export is excluded.")
        path = docs / "plan.md"
        path.write_text(path.read_text().replace("Template = SAMPLE", "").replace("unittest discover -s tests -p test*.py", "fixture procedure"))
        plan = check.Plan(docs)
        _, cid = fx.manifest(plan, "release")
        template = (ecc.ROOT / "docs/verification-template.md").read_text(encoding="utf-8")
        draft = plan.draft("release", cid, template)
        self.assertIn("## Assignments", draft)
        self.assertIn("USE", self.run_cli(*DJANGO))
        rows = fx.observations(plan, draft)
        self.assertIn("| security | PASS |", rows)
        swapped = rows.replace("| security | PASS |", "| ecc-django-security | PASS |")
        with self.assertRaisesRegex(ValueError, "Missing .*security"):
            plan.check_evidence("release", cid, swapped)
        self.assertNotEqual(check.human_state(rows, "release", "fixture"), check.APPROVED)
        self.configure("OFF")
        again = check.Plan(docs)
        self.assertEqual(again.fingerprint, plan.fingerprint)
        self.assertEqual(again.gates, plan.gates)
        self.assertEqual(again.evidence, plan.evidence)

    def test_no_file_writes(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        self.run_cli("doctor")
        self.run_cli(*GO, "--show")
        self.run_cli("route", "qa", "other")
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
