"""Read-only, content-based snapshots of authorized local inputs (Python 3.9+)."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
from stat import S_ISREG, S_ISDIR, S_ISLNK

from workflow_records import require, NAME

UNKNOWN = {"-", "todo", "unknown", "tbd", "latest", "head", "pending", "replace",
           "main", "master", "current", "none", "null", "placeholder", "unset", "tip"}
# Keep this intentionally small. Stage a clean export if outputs live alongside source.
OMIT = {".git", ".codex-graph", "graphify-out", "__pycache__", ".pytest_cache",
        ".mypy_cache", ".ruff_cache", ".venv", "node_modules", ".workflow-inputs"}
RECORDS = {"docs/state", "docs/reports", "docs/candidates", "docs/human-tests", "docs/progress.md",
           "docs/history", "docs/recovery.md", "docs/proofs", "docs/retained.txt"}


def unique_object(items):
    data = dict(items)
    require(len(data) == len(items), "Duplicate JSON key")
    return data


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def pin(value):
    return (isinstance(value, str) and re.fullmatch(NAME, value)
            and value.lower() not in UNKNOWN
            and not re.match(r"(replace|insert|placeholder|pending|todo|tbd|unknown|latest|head)[-._]", value, re.I))


def relative(path):
    return (isinstance(path, str) and path and path != "-" and not path.startswith("/")
            and ":" not in path and "\\" not in path and ".." not in PurePosixPath(path).parts
            and str(PurePosixPath(path)) == path and not any(ord(c) < 32 for c in path))


def inside(root, name):
    require(relative(name), "Invalid relative path")
    path = root
    for part in PurePosixPath(name).parts:
        path = path / part
        if os.name == "nt" and path.exists():
            require(not (getattr(path.lstat(), "st_file_attributes", 0) & 0x400), "Linked path " + name)
        require(not path.is_symlink(), "Unexpected symlink in " + name)
    require(path.resolve().is_relative_to(root.resolve()), "Path escapes root")
    return path


def identity(st):
    return st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def coordination_state(docs):
    """Metadata fence for changing handoff records and authority inputs."""
    states = {}
    stack = [docs]
    allowed = {"state", "history", "reports", "human-tests", "proofs", "candidates", "contracts"}
    while stack:
        folder = stack.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                if folder == docs and entry.name not in allowed and not entry.name.endswith((".md", ".txt")):
                    continue
                st = entry.stat(follow_symlinks=False)
                require(not S_ISLNK(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400,
                        "Linked coordination record")
                states[entry.path] = identity(st)
                if S_ISDIR(st.st_mode):
                    stack.append(entry.path)
    return states


class Scan(dict):
    """Only for a single CLI operation. Never persist file signatures."""
    def __init__(self):
        super().__init__()
        self.stamps = {}
        self.files = {}

    def observe(self, root):
        if root not in self:
            self.stamps[root] = {}
            self.files[root] = inventory(root, self.stamps[root], details=True)
            self[root] = digest(sorted((name, *info) for name, info in self.files[root].items()))
        return self[root]

    def finish(self):
        for root, previous in self.items():
            if os.name != "posix" or os.environ.get("CODEX_WORKFLOW_REHASH") == "1":
                unchanged = inventory(root) == previous
            else:
                unchanged = inventory(root, metadata_only=True) == self.stamps[root]
            require(unchanged, "RECHECK_REQUIRED / frozen inputs changed during evaluation")


def inventory(root, stamps=None, metadata_only=False, details=False):
    """Digest names, executable bits and contents. Do not emit files or follow links."""
    require(not root.is_symlink() and root.is_dir(), "Missing frozen repository " + str(root))
    records = []
    signature = {} if stamps is None else stamps
    stack = [(root, "")]
    while stack:
        folder, prefix = stack.pop()
        with os.scandir(folder) as listing:
            entries = list(listing)
        for entry in entries:
            name = entry.name
            rel = prefix + name
            stat = entry.stat(follow_symlinks=False)
            require(not S_ISLNK(stat.st_mode), "Stage real files instead of symlink " + rel)
            require(not (getattr(stat, "st_file_attributes", 0) & 0x400), "Reparse point " + rel)
            if S_ISDIR(stat.st_mode) and (name in OMIT or rel in RECORDS - {
                    "docs/recovery.md", "docs/progress.md", "docs/retained.txt"}):
                continue
            if S_ISREG(stat.st_mode) and rel in {"docs/recovery.md", "docs/progress.md", "docs/retained.txt"}:
                continue
            # A Git worktree marker contains local paths. Require a clean export.
            require(name != ".git", "Remove Git worktree marker from staged export")
            name = name.casefold()
            require(name not in {".env", ".aws", ".ssh", ".netrc", "secrets", "credentials"}
                    and not name.endswith((".pem", ".key", ".p12", ".pfx"))
                    and not (name.startswith(".env.") and name not in {".env.example", ".env.sample"}),
                    "Use a sanitized frozen copy, sensitive path present")
            if S_ISDIR(stat.st_mode):
                stack.append((entry.path, rel + "/"))
                continue
            require(S_ISREG(stat.st_mode), "Non-regular input " + rel)
            signature[rel] = identity(stat)
            if metadata_only:
                continue
            h = hashlib.sha256()
            with open(entry.path, "rb") as stream:
                require(identity(os.fstat(stream.fileno())) == identity(stat), "Input changed before read " + rel)
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(block)
            require(identity(os.stat(entry.path, follow_symlinks=False)) == identity(stat), "Input changed while reading " + rel)
            records.append((rel, stat.st_mode & 0o111, h.hexdigest()))
    if metadata_only:
        return signature
    require(records, "No files in frozen repository")
    if details:
        return {path: [mode, value] for path, mode, value in sorted(records)}
    return digest(sorted(records))


def template(arch, scope):
    require(scope in arch.targets, "Unknown scope " + scope)
    components = arch.targets[scope]
    roots = {arch.repo[c]: "" for c in components} if arch.enabled else {"project": ""}
    return {"scope": scope, "snapshot": "", "environment": "", "roots": roots,
            "repositories": dict(roots), "components": {c: "" for c in components},
            "contracts": {k: arch.versions[k] for k in arch.contracts.get(scope, set())}}


def observe(arch, scope, roots, cache=None):
    require(isinstance(roots, dict) and roots.keys() == template(arch, scope)["roots"].keys(),
            "Supply each expected repository alias exactly once")
    base = arch.docs.resolve().parent
    seen, hashes = set(), {}
    for key, name in roots.items():
        root = inside(base, name).resolve()
        require(root not in seen, "Duplicate repository location")
        seen.add(root)
        if isinstance(cache, Scan):
            hashes[key] = cache.observe(root)
        elif cache is None or root not in cache:
            hashes[key] = inventory(root)
            if cache is not None:
                cache[root] = hashes[key]
        else:
            hashes[key] = cache[root]
    return hashes


def freeze(arch, scope, env, bindings):
    data = template(arch, scope)
    require(pin(env), "Supply an immutable runtime/configuration pin")
    roots = unique_object([s.partition("=")[::2] for s in bindings])
    if not roots and not arch.enabled:
        roots = {"project": "."}
    cache = Scan()
    hashes = observe(arch, scope, roots, cache)
    cache.finish()
    data.update(environment=env, roots=roots, repositories=hashes, snapshot=digest(hashes),
                components={c: hashes[arch.repo[c]] for c in arch.targets[scope]})
    return data


def candidate(arch, scope, cache=None):
    expected = template(arch, scope)
    path = inside(arch.docs, "candidates/" + scope + ".json")
    require(path.is_file(), "Missing candidate manifest " + str(path))
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    require(isinstance(data, dict) and data.keys() == expected.keys()
            and data["scope"] == scope and data["contracts"] == expected["contracts"],
            "Wrong scope, fields or contract pins in " + str(path))
    for group in ("repositories", "components"):
        values = data[group]
        require(isinstance(values, dict) and values.keys() == expected[group].keys()
                and all(pin(v) for v in values.values()), "Check exact manifest pins for " + group)
    local = cache is None
    if local:
        cache = Scan()
    hashes = observe(arch, scope, data["roots"], cache)
    if local:
        cache.finish()
    require(pin(data["environment"]) and data["snapshot"] == digest(hashes),
            "RECHECK_REQUIRED / stale snapshot or environment for " + scope)
    return "v64-" + digest(data)
