"""v5 regression cases. Imported by selftest.py and runnable on their own."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import check
import test_fixtures as fx


class ArchitectureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.select("multi-app")

    def select(self, example):
        self.docs = self.root / example
        shutil.copytree(Path(__file__).parent / "examples" / example, self.docs)
        for name in ("verification-template.md", "human-test-template.md"):
            shutil.copyfile(check.DEFAULT_DOCS / name, self.docs / name)
        fx.setup(self.docs)
        self.template = (self.docs / "verification-template.md").read_text(encoding="utf-8")
        (self.docs / "reports").mkdir()
        (self.docs / "candidates").mkdir()

    def cli(self, *argv, code=0):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            actual = check.main(argv, self.docs)
        self.assertEqual(code, actual, stream.getvalue())
        return stream.getvalue()

    def replace(self, before, after, name="plan.md"):
        path = self.docs / name
        old = path.read_text(encoding="utf-8")
        self.assertIn(before, old)
        path.write_text(old.replace(before, after), encoding="utf-8")

    def variants(self, cases, name="plan.md"):
        path = self.docs / name
        original = path.read_bytes()
        for a, b in cases:
            with self.subTest(replacement=(a, b)):
                self.replace(a, b, name)
                self.cli("plan", code=1)
                path.write_bytes(original)

    def manifest(self, scope):
        self.assertIn("snapshot", json.loads(self.cli("manifest", scope)))
        path, cid = fx.manifest(check.Plan(self.docs), scope)
        self.assertEqual(cid, self.cli("candidate", scope).strip())
        return path, cid

    def report(self, scope, decision=True, pending=None):
        # Only in a disposable unit-test fixture. No commands, people or CI are involved.
        path, cid = self.manifest(scope)
        draft = self.cli("draft", scope, cid)
        plan = check.Plan(self.docs)
        self.assertIn(plan.arch.summary(scope), draft)
        self.assertIn("BLOCKED", draft)
        draft = fx.observations(plan, draft, {pending})
        (self.docs / "reports" / (scope + ".md")).write_text(draft, encoding="utf-8")
        if decision and scope in plan.gates:
            fx.event(plan, scope, check.WAITING)
            fx.event(plan, scope, check.APPROVED)
        return path, cid

    def test_v4_compatibility(self):
        import hashlib
        raw = (check.DEFAULT_DOCS / "plan-template.md").read_bytes()
        raw = b"\n".join(l for l in raw.split(b"\n") if not l.startswith((b"Architecture =", b"PlatformEngineer =")))
        raw = raw.replace(b"Template = SAMPLE", b"")
        (self.docs / "product-overview.md").write_text("Start. save. Export is excluded.")
        (self.docs / "plan.md").write_bytes(raw)
        p = check.Plan(self.docs)
        self.assertFalse(p.arch.enabled)
        brief = (self.docs / "product-overview.md").read_bytes()
        self.assertNotEqual(p.fingerprint, hashlib.sha256(brief + b"\0" + raw).hexdigest())
        self.cli("draft", "S-00", "legacy42", code=1)
        self.cli("manifest", "S-00")
        self.cli("draft", "S-00", self.manifest("S-00")[1])

    def test_bundled_examples(self):
        for name in ("multi-app", "distributed"):
            self.assertIn("release", self.cli("--example", name, "plan"))
            self.assertIn("ELIGIBLE", self.cli("--example", name, "status"))
            self.assertIn("components", self.cli("--example", name, "manifest", "release"))

    def test_first_ui_per_component_and_qualified_checks(self):
        p = check.Plan(self.docs)
        for sid, key in (("S-01", "web"), ("S-02", "admin"), ("S-03", "mobile")):
            self.assertIn("first interface " + key, p.gates[sid])
            checks = {f"comp.{key}.{test}" for test in ("tests", "build", "e2e", "accessibility", "visual")}
            checks.add(f"contract.catalog.{key}.compatibility")
            self.assertTrue(checks <= p.evidence[sid] <= p.evidence["release"])
        self.assertEqual(p.gates["S-04"], "business")

    def test_combined_first_ui(self):
        self.replace("api,web | web |", "api,web,mobile | web,mobile |")
        self.replace("S-03 | S-00 | NORMAL", "S-03 | S-01 | NORMAL")
        p = check.Plan(self.docs)
        for key in ("web", "mobile"):
            self.assertIn("first interface " + key, p.gates["S-01"])
        self.assertNotIn("S-03", p.gates)

    def test_off_and_milestones(self):
        self.replace("RISK_BASED", "OFF")
        self.assertEqual(set(check.Plan(self.docs).gates), {"release"})
        self.replace("OFF", "MILESTONE")
        self.replace("ui,business", "ui,business,milestone")
        with (self.docs / "plan.md").open("a") as stream:
            stream.write("\n## Milestones\n\n| Checkpoint | Members |\n| --- | --- |\n| S-04 | S-01,S-02,S-03,S-04 |\n")
        self.assertEqual(set(check.Plan(self.docs).gates), {"release", "S-04"})

    def test_targets_must_match_coverage(self):
        self.variants([("MULTI_APP", "SINGLE_APP"), ("MULTI_APP", "TYPO"),
                       ("Architecture =", "Architecture :"), ("Architecture =", "Architecture = MULTI_APP\nArchitecture ="),
                       ("| S-03 | api,mobile", "| S-09 | api,mobile"),
                       ("api,web | web", "bad,web | web"), ("api,web | web", "web | web"),
                       ("api,web | web", "api,web | api"), ("api,web | web", "api,web | -"),
                       ("S-01,S-02,S-03 | NORMAL", "S-01,S-02 | NORMAL"),
                       ("web | catalog |", "web | wrong |"), ("ui,journey", "journey"),
                       ("| catalog |", "| - |"), ("api,admin | admin", "api,admin | web"),
                       ("ui,journey", "ui,journey,boundary"), ("ui,auth", "ui,auth,boundary")])

    def test_registry_errors(self):
        self.variants([("api | web,admin,mobile", "api | web,admin,missing"),
                       ("web,admin,mobile", "web,api"), ("| v1 |", "| latest |"),
                       ("contracts/catalog-v1.md", "contracts/../plan.md"),
                       ("catalog-v1.md", "unknown.md"), ("| catalog |", "| BAD.ID |")],
                      "dependencies.md")
        self.variants([("ui | suite | apps/web", "ui | absent | apps/web"),
                       ("apps/admin", "../other"), ("mobile | ui", "mobile | worker"),
                       ("web | ui", "api | ui")], "components.md")

    def test_platform_routing_and_checks(self):
        self.assertIn("platform.verify", check.Plan(self.docs).evidence["S-00"])
        self.variants([("AUTO", "ALWAYS"), ("AUTO", "ON\nPlatformEngineer = OFF")])
        self.replace("AUTO", "OFF")
        self.assertIn("platform.verify", check.Plan(self.docs).evidence["S-00"])
        self.replace("OFF", "ON")
        self.assertIn("platform.engineer", check.Plan(self.docs).evidence["S-00"])
        self.replace("setup,platform", "setup")
        self.cli("plan", code=1)

    def test_actor_cannot_be_platform_agent(self):
        self.report("S-00")
        _, cid = self.report("S-01")
        self.replace("tester1", "platform_engineer", "reports/S-01.md")
        self.assertIn("human tester", self.cli("check", "S-01", cid, code=1))

    def test_all_modes_and_service_guards(self):
        self.replace("MULTI_APP", "MODULAR_MONOLITH")
        self.assertNotIn("system.resilience", check.Plan(self.docs).evidence["release"])
        self.select("distributed")
        for mode in ("DISTRIBUTED", "MICROSERVICES"):
            if mode == "MICROSERVICES":
                self.replace("DISTRIBUTED", mode)
            p = check.Plan(self.docs)
            self.assertTrue({"ci.orders.build", "ci.worker.build", "ci.system.integrated",
                             "comp.worker.observability", "comp.orders.recovery", "system.resilience",
                             "system.rollback", "system.observability"} <= p.evidence["release"])
            for key in ("integration", "replay", "idempotency", "compatibility"):
                self.assertIn("contract.confirmed.worker." + key, p.evidence["S-01"])
        self.variants([("system.bootstrap", "bootstrap"), ("system.outage", "bad.outage"),
                       ("RELEASE", "LOCAL"), ("HIGH", "NORMAL"), ("| confirmed |", "| - |")])

    def test_declared_impact_handles_cycles(self):
        self.select("distributed")
        self.replace("| contracts/confirmed-v2.md |", "| contracts/confirmed-v2.md |\n"
                     "| ack | api | worker | orders | v1 | contracts/confirmed-v2.md |", "dependencies.md")
        self.replace("| confirmed |", "| confirmed,ack |")
        out = self.cli("impact", "orders")
        self.assertIn("orders, worker", out)
        self.assertIn("ack, confirmed", out)
        self.cli("impact", "other", code=1)

    def test_manifest_validation(self):
        self.select("distributed")
        self.cli("manifest", "../bad", code=1)
        self.cli("candidate", "S-01", code=1)
        path, cid = self.manifest("S-01")
        obj = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(obj, indent=4, sort_keys=True), encoding="utf-8")
        self.assertEqual(self.cli("candidate", "S-01").strip(), cid)
        for key, val in (("scope", "release"), ("environment", ""), ("snapshot", "HEAD"),
                         ("components", {"orders": "1"}), ("repositories", {"sales": "1"}),
                         ("contracts", {"confirmed": "v1"}), ("contracts", {}), ("extra", 3)):
            with self.subTest(key=key):
                path.write_text(json.dumps({**obj, key: val}), encoding="utf-8")
                self.cli("candidate", "S-01", code=1)
        path.write_text('{"a":1,"a":2}', encoding="utf-8")
        self.assertIn("Duplicate", self.cli("candidate", "S-01", code=1))

    def test_multirepo_manifest_drift_blocks_dependents(self):
        self.select("distributed")
        path, cid = self.report("S-00")
        _, dependent = self.report("S-01")
        self.cli("check", "S-01", dependent)
        raw = path.read_text(encoding="utf-8")
        for name in ("sales", "logistics", "orders", "worker"):
            path.write_text(raw.replace(name + "-42", name + "-43"), encoding="utf-8")
            self.assertIn("RECHECK_REQUIRED", self.cli("check", "S-00", cid, code=1))
            self.assertIn("WAITING FOR S-00", self.cli("check", "S-01", dependent, code=1))
        self.assertNotEqual(cid, self.cli("candidate", "S-00").strip())

    def test_ci_prerequisite_and_final_gate(self):
        self.select("distributed")
        _, cid = self.report("S-00", pending="ci.worker.build")
        self.cli("check", "S-00", cid, code=3)
        self.assertIn("WAITING FOR S-00", self.cli("status"))
        for sid in check.Plan(self.docs).order:
            self.report(sid)
        _, cid = self.report("release", decision=False, pending="ci.system.integrated")
        self.cli("check", "release", cid, code=3)
        self.report("release", decision=False)
        self.cli("check", "release", cid, code=4)
        self.report("release")
        self.cli("check", "release", cid)

    def test_guide_waiting_gate_and_full_release(self):
        self.report("S-00")
        _, cid = self.report("S-01", decision=False)
        self.cli("check", "S-01", cid, code=4)
        guide = self.cli("guide", "S-01", cid)
        self.assertIn("Interfaces to exercise — web", guide)
        self.assertIn("S-03 - ELIGIBLE", self.cli("status"))
        self.assertIn("S-04 - WAITING FOR", self.cli("status"))
        for sid in check.Plan(self.docs).order[1:]:
            self.report(sid)
        _, cid = self.report("release", decision=False)
        guide = self.cli("guide", "release", cid)
        self.assertIn("admin, mobile, web", guide)
        self.report("release")
        self.cli("check", "release", cid)
        self.replace("comp.web.tests | PASS", "comp.web.tests | FAIL", "reports/release.md")
        self.cli("check", "release", cid, code=1)

    def test_architecture_inputs_invalidate_reports(self):
        _, cid = self.report("S-00")
        for name in ("components.md", "dependencies.md", "compatibility.md", "environments.md",
                     "contracts/catalog-v1.md"):
            path = self.docs / name
            original = path.read_bytes()
            path.write_bytes(original + b"\nchange\n")
            self.assertIn("stale Plan", self.cli("check", "S-00", cid, code=1))
            path.write_bytes(original)
        self.cli("check", "S-00", cid)


if __name__ == "__main__":
    unittest.main()
