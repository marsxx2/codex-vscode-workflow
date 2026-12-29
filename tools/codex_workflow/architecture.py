"""Topology, version pins and generated verification requirements."""
import hashlib
import inputs
from inputs import digest, pin, relative, UNKNOWN
import re

from workflow_records import NAME, field, local_checks, names, require, table

ARCHITECTURES = {"SINGLE_APP", "MULTI_APP", "MODULAR_MONOLITH", "MICROSERVICES", "DISTRIBUTED"}
KINDS = {"ui", "api", "service", "worker", "library", "module", "platform"}
BOUNDARIES = {"api", "event", "rpc", "package", "module", "data"}
ID = r"[a-z][a-z0-9_-]*"

def setting(text, key, default, allowed):
    rows = re.findall(r"^[ \t]*" + key + r"[ \t]*[=:][^\n]*", text, re.I | re.M)
    if not rows:
        return default
    require(len(rows) == 1, "Duplicate " + key)
    value = field(text, key)
    require(value in allowed, "Invalid " + key + " value " + value)
    return value


class Architecture:
    """Validate the catalog and derive applicable component checks."""

    def __init__(self, docs, plan):
        self.docs = docs
        self.mode = setting(plan, "Architecture", "SINGLE_APP", ARCHITECTURES)
        self.enabled = self.mode != "SINGLE_APP"
        self.final = set()
        self.files = {}
        self.repo, self.kind, self.checks, self.ci = {}, {}, {}, {}
        self.links, self.versions = {}, {}
        self.targets, self.ui, self.contracts = {}, {}, {}
        if not self.enabled:
            require(not re.search(r"^##\s+Targets\s*$", plan, re.M | re.I),
                    "Targets requires a multi-component Architecture")
            return

        catalog = self.read("components.md")
        self.read("environments.md")
        self.read("compatibility.md")
        repos = set()
        for repo, root in table(catalog, "Repositories", "Repo Location"):
            require(re.fullmatch(ID, repo) and repo not in repos and root != "-",
                    "Invalid repository mapping " + repo)
            repos.add(repo)
        for key, kind, repo, path, owner, checks, jobs in table(
                catalog, "Components", "Component Kind Repo Path Owner Checks CI"):
            require(re.fullmatch(ID, key) and key not in self.repo and key != "system",
                    "Invalid or duplicate component " + key)
            require(kind in KINDS and repo in repos and relative(path) and owner.lower() not in UNKNOWN,
                    "Invalid kind, repository, path or owner for " + key)
            self.repo[key], self.kind[key] = repo, kind
            self.checks[key], self.ci[key] = local_checks(checks), names(jobs)
            require(not self.checks[key] & {"tests", "visual", "accessibility", "e2e", "recovery",
                                             "observability", "rollback"}, "Reserved component check suffix")
        require(len(self.repo) >= 2 and set(self.repo.values()) == repos,
                "List at least two components and use every declared repository")

        dependencies = self.read("dependencies.md")
        for key, kind, provider, consumers, version, spec in table(
                dependencies, "Contracts", "Contract Kind Provider Consumers Version Spec",
                allow_empty=True):
            clients = names(consumers)
            require(re.fullmatch(ID, key) and key not in self.links and kind in BOUNDARIES,
                    "Invalid contract ID or kind " + key)
            require(provider in self.repo and clients and clients <= self.repo.keys()
                    and provider not in clients, "Invalid contract endpoints for " + key)
            require(pin(version) and relative(spec) and spec.startswith("contracts/"),
                    "Supply a pinned version and contracts/ spec for " + key)
            self.read(spec)
            self.links[key] = kind, provider, clients
            self.versions[key] = version

        for sid, components, ui, links in table(plan, "Targets", "Slice Components UI Contracts"):
            parts, screens, edges = names(components), names(ui), names(links)
            require(sid not in self.targets and parts and parts <= self.repo.keys(),
                    "Invalid component or duplicate target for " + sid)
            require(screens <= parts and all(self.kind[c] == "ui" for c in screens),
                    "UI must list targeted ui components for " + sid)
            require(edges <= self.links.keys(), "Unknown contract in " + sid)
            self.targets[sid], self.ui[sid], self.contracts[sid] = parts, screens, edges

    def read(self, name):
        path = inputs.inside(self.docs, name)
        require(path.resolve().is_relative_to(self.docs.resolve()) and path.is_file(),
                "Missing or invalid architecture file docs/" + name)
        raw = path.read_bytes()
        require(raw.strip(), "Empty architecture file docs/" + name)
        if name in {"environments.md", "compatibility.md"}:
            text = raw.decode("utf-8-sig")
            if "| Component | Runtime |" in text or "| Contract | Provider version |" in text:
                require(any(re.match(r"^\|\s*[a-zA-Z0-9]", l) and l.count("|") >= 7 and
                            not l.startswith(("| Component |", "| Contract |")) and
                            all(c.strip() not in {"", "-"} for c in l[1:-1].split("|"))
                            for l in text.splitlines()), "Unfilled " + name)
            require(len(text.strip()) >= 30, "Incomplete " + name)
        self.files[name] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")

    def fingerprint(self, base):
        return digest([base, self.files]) if self.enabled else base

    def jobs(self, sid, jobs):
        if not self.enabled:
            return jobs
        parts = self.targets.get(sid, set()) if sid != "release" else set(self.repo)
        for job in jobs:
            owner, _, suffix = job.partition(".")
            require(owner in parts | {"system"} and re.fullmatch(NAME, suffix),
                    f"{sid}: use component.job or system.job for CI entry {job}")
        return jobs | {c + "." + j for c in parts for j in self.ci[c]}

    def apply(self, plan):
        if not self.enabled:
            return
        require(self.targets.keys() == plan.flags.keys(), "Targets must cover every slice exactly once")
        covered, pairs = set(), set()
        first_ui, prior = {}, {}
        for sid in plan.order:
            parts, screens = self.targets[sid], self.ui[sid]
            flags, checks = plan.flags[sid], plan.evidence[sid]
            require(bool(screens) == ("ui" in flags), sid + " must match ui flag and UI targets")
            require("boundary" not in flags or self.contracts[sid],
                    sid + " needs a changed contract for boundary")
            # Only first UI checkpoints matter. Keep small propagated sets, not all ancestors.
            prior[sid] = set()
            for dep in plan.deps[sid]:
                prior[sid].update(prior[dep])
            for screen in screens:
                first = first_ui.setdefault(screen, sid)
                if plan.human_mode == "RISK_BASED" and first != sid:
                    require(first in prior[sid] or "human" in flags,
                            f"{sid}: depend on first UI {first} for {screen} or require human")
            if sid in {first_ui[screen] for screen in screens}:
                prior[sid].add(sid)
            covered.update(parts)
            for key in parts:
                local = self.checks[key] | {"tests"}
                if key in screens:
                    local |= {"visual", "accessibility", "e2e"}
                checks.update(f"comp.{key}.{test}" for test in local)
            for key in self.contracts[sid]:
                kind, provider, clients = self.links[key]
                tested = clients & parts
                require(provider in parts and tested, f"{sid}: target both sides of {key}")
                require("boundary" not in flags or clients <= parts,
                        f"{sid}: include every consumer of changed contract {key}")
                for client in tested:
                    pairs.add((key, client))
                    prefix = f"contract.{key}.{client}."
                    checks.update(prefix + t for t in ("compatibility", "integration"))
                    if kind == "event":
                        checks.update(prefix + t for t in ("replay", "idempotency"))
        require(covered == self.repo.keys(), f"Untargeted components {sorted(self.repo.keys() - covered)}")
        missing = {(k, c) for k, (_, _, cs) in self.links.items() for c in cs} - pairs
        require(not missing, f"Missing contract coverage for {sorted(missing)}")
        self.targets["release"] = set(self.repo)
        self.contracts["release"] = set(self.links)
        self.ui["release"] = {c for c, kind in self.kind.items() if kind == "ui"}
        require(self.ui["release"] == first_ui.keys(),
                f"Missing UI targets {sorted(self.ui['release'] - first_ui.keys())}")
        self.final.update({"system.e2e", "system.startup", "system.compatibility"})
        for c in self.ui["release"]:
            self.final.update(f"comp.{c}.{t}" for t in ("visual", "accessibility", "e2e"))
        if self.mode in {"MICROSERVICES", "DISTRIBUTED"}:
            self.final.update({"system.resilience", "system.observability", "system.rollback"})
            for c, kind in self.kind.items():
                if kind in {"service", "api", "worker"}:
                    self.final.update(f"comp.{c}.{t}" for t in ("recovery", "observability", "rollback"))

    def summary(self, scope):
        def show(items):
            return ", ".join(sorted(items)) or "-"
        return (f"{scope} — components {show(self.targets[scope])} / UI {show(self.ui[scope])}"
                f" / contracts {show(self.contracts[scope])}")

    def template(self, scope):
        return inputs.template(self, scope)

    def candidate(self, scope):
        return inputs.candidate(self, scope)

    def impact(self, key):
        require(key in self.repo, "Unknown component " + key)
        affected, contracts = {key}, set()
        while True:
            before = len(affected)
            for name, (_, provider, clients) in self.links.items():
                if provider in affected:
                    contracts.add(name)
                    affected.update(clients)
            if len(affected) == before:
                break
        scopes = {s for s, parts in self.targets.items() if affected & parts and s != "release"}
        return "\n".join(title + " — " + (", ".join(sorted(items)) or "-")
                         for title, items in [("Components", affected), ("Contracts", contracts),
                                              ("Review slices", scopes)]) + \
            "\nConfirm against sources, external consumers and runtime tests."
