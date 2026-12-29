"""Optional local Graphify integration. No model calls, installs, hooks or gate writes."""
import argparse
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[2]
CACHE = ".codex-graph"
POLICY = "tools/codex_workflow/graph-policy.json"
SKIP = 5
CODE = set((".py .pyi .js .jsx .mjs .cjs .ts .tsx .mts .cts .vue .svelte .java .kt .kts "
            ".cs .go .rs .rb .swift .php .c .cc .cpp .h .hpp .m .mm .scala .sql .sh .bash "
            ".ps1 .dart .lua .jl .ex .exs .groovy .zig .f90 .v .sv .tf .pas .clj .r").split())
READS = ("query", "affected", "callers", "tests", "path", "cycles", "impact")


class Fallback(Exception):
    """The graph cannot safely answer. Continue the ordinary source workflow."""


def ensure(condition, reason):
    if not condition:
        raise Fallback(reason)


def read_json(path):
    def unique(items):
        ensure(len(items) == len(dict(items)), "duplicate JSON key")
        return dict(items)
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    ensure(isinstance(data, dict), "expected a JSON object in " + path.name)
    return data


def config(root):
    for name in (POLICY, ".graphifyignore", ".graphifyrc", ".gitignore"):
        path = root
        for part in Path(name).parts:
            path = path / part
            ensure(not path.is_symlink(), "linked graph control")
    cfg = read_json(root / POLICY)
    ensure(set(cfg) == {"mode", "auto_min_source_files", "sync_timeout_seconds",
                        "read_timeout_seconds", "max_output_chars"}, "unexpected graph policy keys")
    ensure(cfg.get("mode") in ("AUTO", "ON", "OFF"), "unknown graph policy")
    ensure(cfg["mode"] != "OFF", "disabled by policy")
    for key in ("auto_min_source_files", "sync_timeout_seconds", "read_timeout_seconds",
                "max_output_chars"):
        ensure(type(cfg.get(key)) is int and 0 < cfg[key] <= 1000000, "invalid " + key)
    ensure(256 <= cfg["max_output_chars"] <= 65536, "max_output_chars must be 256..65536")
    rc = {}
    for line in (root / ".graphifyrc").read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        ensure(key in {"query_budget", "query_depth"} and key not in rc and value.strip().isdigit(),
               "duplicate or invalid .graphifyrc setting")
        rc[key] = int(value.strip())
    ensure(0 < rc.get("query_budget", 0) <= 65536 and 1 <= rc.get("query_depth", 0) <= 6,
           "check query_budget and query_depth in .graphifyrc")
    return {**cfg, **rc}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inventory(root):
    """Conservative freshness scan. Graphify itself applies full ignore semantics."""
    rules = (root / ".graphifyignore").read_text(encoding="utf-8-sig").splitlines()
    patterns = [x.strip() for x in rules if x.strip() and not x.strip().startswith("#")]
    # Only prune simple literal directories. More complicated rules may reinclude files.
    dirs = {p[:-1] for p in patterns if re.fullmatch(r"[\w.-]+/", p)}
    ignored = {p for p in patterns if re.fullmatch(r"[\w.-]+\Z", p)}
    masks = [p for p in patterns if re.fullmatch(r"[\w.*-]+", p) and "*" in p]
    if any(p.startswith("!") for p in patterns):
        # Avoid opening private paths on an ambiguous re-inclusion. Use direct source review.
        raise Fallback("ignore negation requires direct inspection")
    skip = {".git", CACHE, "graphify-out"} | dirs
    controls = {".graphifyrc", ".graphifyignore", ".gitignore"}
    h = hashlib.sha256()
    count = 0

    # One directory enumeration. POSIX ctime records changes even if a prior mtime
    # is restored. On Windows ctime may be creation time, so also hash code bytes.
    pending = [(root, "")]
    while pending:
        folder, prefix = pending.pop()
        with os.scandir(folder) as scan:
            entries = sorted(scan, key=lambda e: e.name)
        for entry in entries:
            name = entry.name
            rel = prefix + name
            ensure(not entry.is_symlink(), "linked input requires direct inspection")
            if entry.is_dir(follow_symlinks=False):
                if name not in skip and rel + "/" not in patterns:
                    pending.append((entry.path, rel + "/"))
                continue
            if name in ignored or rel in patterns or any(fnmatch.fnmatchcase(name, p) for p in masks):
                continue
            if not entry.is_file(follow_symlinks=False):
                continue
            suffix = os.path.splitext(name)[1].lower()
            if suffix in {".md", ".txt", ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".mp4"}:
                continue
            if suffix in CODE:
                count += 1
            st = entry.stat(follow_symlinks=False)
            sig = (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
            if name in controls or (os.name == "nt" and suffix in CODE):
                sig += (digest(Path(entry.path)),)
            h.update(json.dumps([rel, sig]).encode("ascii"))
    return count, h.hexdigest()


def tool(root):
    location = shutil.which("graphify")
    ensure(location, "Graphify CLI unavailable (optional package graphifyy)")
    path = Path(location).absolute()
    ensure(not path.resolve().is_relative_to(root), "use a trusted Graphify installation outside this repo")
    ensure(path.suffix.lower() not in {".cmd", ".bat"}, "use a Graphify executable")
    return str(path)


def invoke(exe, root, out, args, timeout):
    # Use the installed CLI directly. No shell, provider credentials or inherited graph routing.
    keep = {"PATH", "SYSTEMROOT", "WINDIR", "PATHEXT", "COMSPEC", "HOME", "USERPROFILE",
            "APPDATA", "LOCALAPPDATA", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    env.update(GRAPHIFY_OUT=str(out), GRAPHIFY_BACKEND="none", GRAPHIFY_QUERY_LOG_DISABLE="1",
               GRAPHIFY_NO_TIPS="1", GRAPHIFY_NO_CTA="1", GRAPHIFY_VIZ_NODE_LIMIT="0",
               PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    # Discard stderr and terminate on stdout overflow. Never collect unbounded pipe data.
    data = bytearray()
    limit = 256 * 1024
    with subprocess.Popen([exe, *args], cwd=root, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, shell=False) as process:
        def drain():
            while len(data) <= limit:
                chunk = process.stdout.read1(min(16384, limit + 1 - len(data)))
                if not chunk:
                    return
                data.extend(chunk)
            process.kill()
        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
        reader.join(timeout=1)
        ensure(not reader.is_alive() and len(data) <= limit, "CLI output limit or unfinished stream")
    if process.returncode:
        lookup = args[0] in READS
        reason = {3: "ambiguous symbol", 4: "no matching node"}.get(process.returncode) if lookup else None
        raise Fallback(reason or f"Graphify {args[0]} returned {process.returncode}")
    return data.decode("utf-8", errors="replace").strip()


@contextmanager
def writer(cache):
    cache.mkdir(exist_ok=True)
    lock = cache / "writer.lock"
    try:
        stream = lock.open("x", encoding="ascii")
    except FileExistsError:
        raise Fallback("another index writer is active")
    try:
        with stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        lock.unlink(missing_ok=True)


def check_files(out):
    for name in ("graph.json", "manifest.json", ".graphify_build.json"):
        p = out / name
        ensure(not p.is_symlink() and p.is_file() and p.stat().st_size, "invalid index file " + name)
    ensure(read_json(out / ".graphify_build.json").get("code_only") is True,
           "index lacks code-only provenance")
    ensure(not (out / "needs_update").exists(), "Graphify marked the index stale")
    return (digest(out / "graph.json"), digest(out / "manifest.json"), digest(out / ".graphify_build.json"))


def existing(root, cache, exe):
    marker = cache / "current.json"
    ensure(marker.is_file() and not marker.is_symlink(), "no verified local index")
    state = read_json(marker)
    name = state.get("directory", "")
    ensure(isinstance(name, str) and re.fullmatch(r"index-[a-zA-Z0-9_-]+", name), "invalid index location")
    out = cache / name
    ensure(not out.is_symlink() and out.resolve().parent == cache, "index path changed")
    ensure(state.get("root") == str(root) and state.get("cli") == [exe, Path(exe).stat().st_mtime_ns],
           "different checkout or CLI installation")
    ensure(list(check_files(out)) == state.get("artifacts"), "index modified outside coordinator sync")
    ensure(isinstance(state.get("version"), str), "index has no CLI version")
    return state, out


def sync(root, cache, exe, cfg, rebuild, count, before):
    with writer(cache):
        state = None
        if not rebuild:
            try:
                state, out = existing(root, cache, exe)
            except (Fallback, ValueError, OSError):
                state = None
        if state and state.get("inputs") == before:
            return f"FRESH / {state['version']} / {count} source files / index unchanged"
        version = invoke(exe, root, CACHE, ["--version"], cfg["read_timeout_seconds"])
        ensure(re.fullmatch(r"graphify [0-9]+\.[0-9]+\.[0-9]+(?:[.\w+-]*)", version), "unrecognized Graphify CLI")
        if state and state.get("version") != version:
            state = None
        marker = cache / "current.json"
        # Invalidate before writing. An interrupted build cannot be treated as fresh.
        if marker.is_symlink():
            raise Fallback("invalid cache marker")
        marker.unlink(missing_ok=True)
        if state:
            args = ["update", ".", "--no-cluster"]
        else:
            out = Path(tempfile.mkdtemp(prefix="index-", dir=cache))
            args = ["extract", ".", "--code-only", "--no-cluster"]
        invoke(exe, root, out.relative_to(root), args, cfg["sync_timeout_seconds"])
        artifacts = check_files(out)
        graph = read_json(out / "graph.json")
        ensure(isinstance(graph.get("nodes"), list) and graph["nodes"]
               and isinstance(graph.get("links", graph.get("edges")), list), "empty or unsupported graph")
        ensure(inventory(root)[1] == before, "inputs changed during indexing")
        record = dict(directory=out.name, root=str(root), version=version, inputs=before,
                      cli=[exe, Path(exe).stat().st_mtime_ns], artifacts=list(artifacts))
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=cache, delete=False) as tmp:
            json.dump(record, tmp)
        os.replace(tmp.name, marker)
        return f"FRESH / {version} / {args[0]} / {count} source files / {len(graph['nodes'])} nodes"


def fresh(root, cache, exe, inputs):
    ensure(not (cache / "writer.lock").exists(), "index refresh in progress")
    state, out = existing(root, cache, exe)
    ensure(state.get("inputs") == inputs, "source changes since last sync")
    return state, out


def lookup(root, exe, out, cfg, action, terms):
    args = [action, *terms]
    if action in ("query", "affected"):
        args.extend(["--depth", str(cfg["query_depth"])])
    if action == "query":
        args.extend(["--budget", str(cfg["query_budget"])])
    # Graphify query/path touch a stamp next to the graph. Keep it out of the shared cache.
    if action in ("query", "path"):
        with tempfile.TemporaryDirectory(prefix="codex-graph-read-") as temp:
            graph = Path(temp) / "graph.json"
            shutil.copyfile(out / "graph.json", graph)
            value = invoke(exe, root, temp, args + ["--graph", str(graph)], cfg["read_timeout_seconds"])
            value = value.replace(str(graph), "local graph").replace(
                str(Path(graph.parent.name) / graph.name), "local graph")
    else:
        value = invoke(exe, root, out.relative_to(root), args, cfg["read_timeout_seconds"])
    ensure(value, "empty graph response")
    return value


def clip(value, limit):
    marker = "\n[truncated / inspect source]"
    return value if len(value) <= limit else value[:limit - len(marker)] + marker


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("status", help="Check policy, tool availability and index freshness")
    refresh = sub.add_parser("sync", help="Coordinator only. Build or update a local code index")
    refresh.add_argument("--coordinator", action="store_true", required=True)
    refresh.add_argument("--rebuild", action="store_true", help="Build a new isolated index")
    for action in READS:
        cmd = sub.add_parser(action)
        if action != "cycles":
            cmd.add_argument("terms", nargs=2 if action == "path" else 1)
    args = parser.parse_args(argv)
    root = root.resolve()
    try:
        cfg = config(root)
        cache = root / CACHE
        ensure(not cache.is_symlink() and cache.resolve().parent == root, "invalid cache directory")
        terms = getattr(args, "terms", [])
        ensure(all(t.strip() and not t.lstrip().startswith("-") and len(t) <= 500
                   and not any(ord(ch) < 32 for ch in t) for t in terms), "invalid lookup term")
        exe = tool(root)
        count, inputs = inventory(root)
        if cfg["mode"] == "AUTO":
            ensure(count >= cfg["auto_min_source_files"],
                   f"AUTO / {count} source files, below {cfg['auto_min_source_files']}")
        if args.action == "sync":
            print(sync(root, cache, exe, cfg, args.rebuild, count, inputs))
            return 0
        state, out = fresh(root, cache, exe, inputs)
        if args.action == "status":
            print(f"FRESH / {state['version']} / {count} source files / {inputs[:12]}")
            return 0
        if args.action == "impact":
            value = lookup(root, exe, out, cfg, "affected", terms)
            try:
                tests = lookup(root, exe, out, cfg, "tests", terms)
            except Fallback as exc:
                if str(exc) not in {"ambiguous symbol", "no matching node"}:
                    raise
                tests = "No reliable test lookup. Inspect the test suite directly."
            header = f"Static leads / source snapshot {inputs[:12]}\n"
            label = "\nRelated tests\n"
            budget = (cfg["max_output_chars"] - 1 - len(header) - len(label)) // 2
            value = header + clip(value, budget) + label + clip(tests, budget)
        else:
            value = lookup(root, exe, out, cfg, args.action, terms)
        ensure(fresh(root, cache, exe, inventory(root)[1])[0] == state, "index changed during lookup")
        print(clip(value, cfg['max_output_chars'] - 1))
        return 0
    except (Fallback, OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        message = str(exc) if isinstance(exc, Fallback) else type(exc).__name__
        print(f"FALLBACK / {message} / use source, diff and tests", file=sys.stderr)
        return SKIP


if __name__ == "__main__":
    sys.exit(main())
