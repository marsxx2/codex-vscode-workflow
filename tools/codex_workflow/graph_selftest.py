"""Disposable tests for graph.py. Use --live to add a real CLI integration run."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import graph

LIVE = "--live" in sys.argv
if LIVE:
    sys.argv.remove("--live")


class Fixture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.cache = self.root / graph.CACHE
        for name in [".graphifyignore", ".graphifyrc", ".gitignore", graph.POLICY]:
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(graph.ROOT / name, dest)
        self.source = self.put("src/core.py", "def subtotal(x): return x + 1\n")
        self.app = self.put("src/app.py", "from .core import subtotal\ndef invoice(x): return subtotal(x)\n")
        self.put("tests/test_app.py", "from src.app import invoice\ndef test_invoice(): assert invoice(0) == 1\n")
        for name in ["secrets/fixture.py", "docs/reports/output.py", "tools/codex_workflow/tool.py",
                     ".env.local", "node_modules/fixture.js", "dist/bundle.js"]:
            self.put(name, "def omitted_fixture(): pass")
        self.mode("ON")

    def mode(self, mode):
        cfg = graph.read_json(self.root / graph.POLICY)
        cfg["mode"] = mode
        self.put(graph.POLICY, json.dumps(cfg))

    def put(self, path, text):
        dest = self.root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        return dest

    def cli(self, *args, code=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = graph.main(args, root=self.root)
        self.assertEqual(code, result, output.getvalue())
        return output.getvalue()

    def sync(self, code=0):
        return self.cli("sync", "--coordinator", code=code)

    def out(self):
        return self.cache / graph.read_json(self.cache / "current.json")["directory"]


class Offline(Fixture):
    def setUp(self):
        super().setUp()
        self.calls = []
        self.writer = patch.object(graph, "invoke", side_effect=self.simulate)
        self.writer.start()
        self.addCleanup(self.writer.stop)
        program = patch.object(graph, "tool", return_value=sys.executable)
        program.start()
        self.addCleanup(program.stop)

    def simulate(self, exe, root, out, args, timeout):
        self.calls.append(args)
        if args[0] == "--version":
            return "graphify 0.9.134"
        if args[0] in ("extract", "update"):
            self.put(out / "graph.json", json.dumps({"nodes": [{"id": "a"}], "links": []}))
            self.put(out / "manifest.json", '{"src/core.py":{}}')
            self.put(out / ".graphify_build.json", '{"code_only":true}')
        return "fixture result"

    def test_modes_and_threshold(self):
        self.mode("OFF")
        self.sync(graph.SKIP)
        self.mode("AUTO")
        self.assertIn("below", self.sync(graph.SKIP))
        self.assertFalse(self.cache.exists())
        self.assertFalse(self.calls)
        for i in range(9):
            self.put(f"src/lib{i}.py", "def example(): pass\n")
        self.assertIn("extract", self.sync())

    def test_initial_incremental_and_reuse(self):
        self.sync()
        self.assertIn(["extract", ".", "--code-only", "--no-cluster"], self.calls)
        calls = len(self.calls)
        self.assertIn("unchanged", self.sync())
        self.assertEqual(len(self.calls), calls)
        self.source.write_text("def subtotal(x): return x + 2\n", encoding="utf-8")
        self.cli("status", code=graph.SKIP)
        self.cli("query", "subtotal", code=graph.SKIP)
        self.sync()
        self.assertEqual(self.calls[-1], ["update", ".", "--no-cluster"])
        self.cli("status")

    def test_freshness_new_deleted_and_renamed(self):
        self.sync()
        new = self.put("src/new.ts", "export const test = 42")
        self.cli("affected", "subtotal", code=graph.SKIP)
        self.sync()
        new = new.rename(new.with_name("newer.ts"))
        self.cli("status", code=graph.SKIP)
        self.sync()
        new.unlink()
        self.cli("status", code=graph.SKIP)

    def test_same_length_same_timestamp(self):
        self.sync()
        old = self.source.stat()
        self.source.write_text("def subtotal(x): return x + 7\n", encoding="utf-8")
        os.utime(self.source, ns=(old.st_atime_ns, old.st_mtime_ns))
        self.cli("status", code=graph.SKIP)

    def test_cache_report_ignores_and_gate_isolation(self):
        from check import Plan
        self.put("docs/product-overview.md", "Start and save. Export is excluded.")
        self.put("docs/plan.md", (graph.ROOT / "docs/plan-template.md").read_text(encoding="utf-8").replace("Template = SAMPLE", ""))
        report = self.put("docs/reports/release.md", "Fixture human decision. Do not modify.")
        original = report.read_bytes()
        plan = Plan(self.root / "docs")
        snapshot = graph.inventory(self.root)
        self.assertEqual(snapshot[0], 3)
        self.sync()
        self.put("docs/reports/note.py", "def arbitrary(): pass")
        self.put("graphify-out/cache/data.py", "def arbitrary(): pass")
        self.put("docs/human-tests/check.md", "Synthetic observation")
        self.put("docs/candidates/S-01.json", '{"snapshot":"synthetic"}')
        self.assertEqual(snapshot, graph.inventory(self.root))
        self.assertEqual(original, report.read_bytes())
        current = Plan(self.root / "docs")
        self.assertEqual((plan.fingerprint, plan.gates), (current.fingerprint, current.gates))
        self.cli("status")

    def test_lock_and_coordinator_flag(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            graph.main(["sync"], root=self.root)
        self.sync()
        lock = self.put(".codex-graph/writer.lock", "0")
        self.sync(graph.SKIP)
        self.cli("tests", "subtotal", code=graph.SKIP)
        self.assertTrue(lock.exists())

    def test_tool_missing(self):
        with patch.object(graph, "tool", side_effect=graph.Fallback("CLI unavailable")):
            self.assertIn("unavailable", self.sync(graph.SKIP))
            self.assertFalse(self.cache.exists())

    def test_index_corruption_and_recovery(self):
        self.sync()
        previous = self.out()
        (previous / "graph.json").write_text("{}", encoding="utf-8")
        self.cli("query", "subtotal", code=graph.SKIP)
        self.sync()
        self.assertNotEqual(previous, self.out())
        self.assertTrue(previous.exists())
        (self.out() / ".graphify_build.json").write_text('{"code_only":false}', encoding="utf-8")
        self.cli("status", code=graph.SKIP)

    def test_failed_update_stays_unavailable(self):
        self.sync()
        self.put("src/fresh.py", "pass")
        def timeout(exe, root, out, args, seconds):
            if args[0] == "update":
                raise subprocess.TimeoutExpired("graphify", seconds)
            return self.simulate(exe, root, out, args, seconds)
        with patch.object(graph, "invoke", side_effect=timeout):
            self.sync(graph.SKIP)
        self.assertFalse((self.cache / "writer.lock").exists())
        self.cli("status", code=graph.SKIP)
        self.assertIn("extract", self.sync())

    def test_change_mid_build_or_lookup(self):
        def edit(exe, root, out, args, seconds):
            if args[0] == "extract" and not (root / "src/changed.py").exists():
                self.put("src/changed.py", "pass")
            if args[0] == "affected":
                self.put("src/changed.py", "change")
            return self.simulate(exe, root, out, args, seconds)
        with patch.object(graph, "invoke", side_effect=edit):
            self.sync(graph.SKIP)
            self.cli("status", code=graph.SKIP)
            self.sync()
            text = self.cli("affected", "subtotal", code=graph.SKIP)
            self.assertNotIn("fixture result", text)

    def test_query_limits_and_argument_safety(self):
        self.sync()
        self.cli("query", "invoice")
        self.assertEqual(self.calls[-1][:6], ["query", "invoice", "--depth", "2", "--budget", "1500"])
        self.cli("affected", "subtotal")
        self.assertEqual(self.calls[-1], ["affected", "subtotal", "--depth", "2"])
        n = len(self.calls)
        self.cli("query", "--", "--force", code=graph.SKIP)
        self.assertEqual(n, len(self.calls))
        with patch.object(graph, "invoke", return_value="x" * 10000):
            self.assertIn("truncated", self.cli("tests", "invoice"))

    def test_bad_policy_and_rebuild(self):
        self.sync()
        old = self.out()
        self.cli("sync", "--coordinator", "--rebuild")
        self.assertNotEqual(old, self.out())
        self.put(".graphifyrc", "query_depth=7\nquery_budget=100")
        self.cli("status", code=graph.SKIP)


@unittest.skipUnless(LIVE, "supply --live for Graphify CLI integration")
class Live(Fixture):
    def test_local_graph_lifecycle(self):
        self.assertIsNotNone(shutil.which("graphify"), "Install the optional Graphify CLI first")
        self.assertIn("extract", self.sync())
        self.assertIn("unchanged", self.sync())
        out = self.out()
        self.assertNotIn("omitted_fixture", (out / "graph.json").read_text(encoding="utf-8"))
        def files():
            return {f: graph.digest(f) for f in out.rglob("*") if f.is_file()}
        baseline = files()
        self.assertIn("subtotal", self.cli("query", "subtotal"))
        self.assertIn("invoice", self.cli("affected", "subtotal"))
        self.assertIn("invoice", self.cli("callers", "subtotal"))
        self.assertIn("test_invoice", self.cli("tests", "invoice"))
        self.assertIn("subtotal", self.cli("path", "invoice", "subtotal"))
        self.assertIn("test_invoice", self.cli("impact", "invoice"))
        self.cli("cycles")
        self.assertEqual(files(), baseline, "Lookups mutated the shared graph")
        with self.app.open("a", encoding="utf-8") as f:
            f.write("def quarterly(x): return subtotal(x)\n")
        self.cli("query", "subtotal", code=graph.SKIP)
        self.assertIn("update", self.sync())
        self.assertIn("quarterly", self.cli("affected", "subtotal"))
        self.assertEqual(out, self.out())


if __name__ == "__main__":
    unittest.main()
