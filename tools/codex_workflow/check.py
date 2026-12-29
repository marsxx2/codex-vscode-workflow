"""Offline review aid. Reads a plan and reports. Never runs project commands."""
import argparse
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

# The command may run in a read-only verification checkout.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

import inputs
import gates
import ledger
import recovery
import lifecycle
import state
import receipts
from architecture import Architecture, setting
from gates import WAITING, APPROVED, RETURNED, AGENT_NAMES, human_state
from workflow_records import declarations, field, local_checks, names, require, table

BASE = {"build", "format", "lint", "types", "tests", "controls", "review"}
OPTIONAL = {"build", "format", "lint", "types", "dependency-audit"}
SECURITY = {"security", "secrets", "dependency-audit", "static-analysis"}
FINAL = {"qa", "clean-start", "regression", "cross-feature", "overview", "resolutions"}
FLAGS = {"ui", "setup", "complex", "security", "qa", "ci-block", "journey", "business",
         "calculation", "auth", "material", "milestone", "human", "platform", "boundary"}
MODES = {"OFF", "EVERY_SLICE", "RISK_BASED", "MILESTONE"}
RISK_FLAGS = {"business", "calculation", "auth", "material"}
HIGH_FLAGS = {"auth", "boundary", "private", "payment", "migration", "destructive", "broad"}
FLAGS.update(HIGH_FLAGS)
SCOPE = r"S-\d{2,}"
DEFAULT_DOCS = Path(__file__).resolve().parents[2] / "docs"


def dependency_order(deps):
    remaining = {node: len(needs) for node, needs in deps.items()}
    children = {node: [] for node in deps}
    for node, needs in deps.items():
        for parent in needs:
            require(parent in children, "Unknown prerequisite " + parent)
            children[parent].append(node)
    ready = sorted(k for k, n in remaining.items() if not n)
    order = []
    while ready:
        order.extend(ready)
        wave = []
        for parent in ready:
            for child in children[parent]:
                remaining[child] -= 1
                if remaining[child] == 0:
                    wave.append(child)
        ready = sorted(wave)
    require(len(order) == len(deps), "Cycle in slice dependencies")
    return order


def ancestors(deps, scope):
    pending, seen = [scope], set()
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(deps[node])
    return seen


def milestones(text, plan):
    points = {s for s, flags in plan.flags.items() if "milestone" in flags}
    if not points and not re.search(r"^## Milestones", text, re.M):
        return
    seen = set()
    for point, members in table(text, "Milestones", "Checkpoint Members"):
        group = names(members)
        require(point in points - seen and point in group and len(group) > 1,
                "Declare each milestone with its members including the checkpoint")
        before = ancestors(plan.deps, point)
        require(group <= before, "Milestone lacks prerequisites " + point)
        for sid in plan.order:
            if sid not in before and group & plan.deps[sid]:
                require(point in ancestors(plan.deps, sid), "Milestone bypass " + sid)
        seen.add(point)
    require(seen == points, "Missing milestone membership")


class Plan:
    def __init__(self, docs):
        require(not docs.is_symlink(), "Unexpected linked docs root")
        self.docs = docs
        brief = inputs.inside(docs, "product-overview.md").read_bytes()
        original = brief.decode("utf-8-sig")
        require("Replace these questions with your brief" not in original, "Unfilled product overview")
        require(original.strip(), "Empty product overview")
        raw = inputs.inside(docs, "plan.md").read_bytes()
        definitions = {}
        for file in ("requirements", "design", "contracts", "ux", "test-plan", "threat-model",
                     "approved-changes", "environments", "compatibility"):
            source = inputs.inside(docs, file + ".md")
            if source.exists():
                value = source.read_bytes()
                require(value.strip(), "Empty " + file)
                definitions[file] = hashlib.sha256(value).hexdigest()
                if file in {"approved-changes", "requirements"}:
                    if file == "approved-changes":
                        original += "\n" + value.decode("utf-8-sig")
                    else:
                        definitions["ids"] = sorted(set(re.findall(r"\b(?:B|REQ|AC)-\d{2,}\b", value.decode("utf-8-sig"))))
        self.fingerprint = hashlib.sha256(brief + b"\0" + raw).hexdigest()
        text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        require("Template = SAMPLE" not in text, "Replace sample plan and remove template marker")
        declarations(text, ("Testers", "Mode", "HumanTesting", "PlatformEngineer", "Architecture"))
        self.testers = gates.testers(text)
        self.human_mode = field(text, "HumanTesting")
        require(self.human_mode in MODES, "Invalid HumanTesting policy")
        self.platform = setting(text, "PlatformEngineer", "AUTO", {"AUTO", "ON", "OFF"})
        self.arch = Architecture(docs, text)
        self.fingerprint = inputs.digest(["6.4", self.arch.fingerprint(self.fingerprint), definitions])
        self.flags, self.risks = {}, {}
        self.mode = field(text, "Mode")
        require(self.mode in {"LOCAL", "RELEASE"}, "Use LOCAL or RELEASE")
        self.out = set()
        self.evidence = {}
        self.proof = {}
        self.surveys = {}
        self.scan = None
        self.blocking = set()
        deps, explicit, all_jobs = {}, set(), set()
        omitted = set()
        for key, reason in table(text, "Inapplicable", "Check Basis", allow_empty=True):
            require(key in OPTIONAL and key not in omitted and gates.meaningful(reason),
                    "Invalid or repeated inapplicable default " + key)
            omitted.add(key)
        for sid, needs, risk, tags, extra, ci in table(
                text, "Slices", "Slice Depends Risk Flags Checks CI"):
            require(re.fullmatch(SCOPE, sid) and sid not in deps, "Invalid or duplicate slice " + sid)
            require(risk in {"LOW", "NORMAL", "HIGH"}, "Unknown risk for " + sid)
            flags, checks, jobs = names(tags), local_checks(extra), names(ci)
            require(flags <= FLAGS, f"{sid}: unknown flags {sorted(flags - FLAGS)}")
            self.flags[sid], self.risks[sid] = flags, risk
            deps[sid] = names(needs)
            self.unique(checks, explicit)
            explicit.update(checks)
            jobs = self.arch.jobs(sid, jobs)
            all_jobs.update(jobs)
            required = BASE | checks | {"ci." + j for j in jobs}
            if risk != "LOW" or flags & {"ui", "qa", "journey", "business", "calculation", "material"}:
                required.add("qa")
            if risk == "HIGH" or "security" in flags:
                required.update(SECURITY)
            if risk == "HIGH":
                required.update({"clean-start", "regression"})
            if "setup" in flags or sid == "S-00":
                required.add("clean-start")
            if "ui" in flags:
                required.update({"visual", "accessibility"})
            if "platform" in flags:
                required.add("platform.verify")
                if self.platform == "ON":
                    required.add("platform.engineer")
            if HIGH_FLAGS & flags:
                require(risk == "HIGH", sid + " requires HIGH risk for " + ",".join(sorted(flags & HIGH_FLAGS)))
            if "ci-block" in flags:
                require(jobs, sid + " needs a CI job for ci-block")
                self.blocking.add(sid)
            self.evidence[sid] = required - omitted
        self.order = dependency_order(deps)
        self.deps = {**deps, "release": set(deps)}
        if self.platform == "ON":
            require(any("platform" in f for f in self.flags.values()),
                    "PlatformEngineer ON requires a platform slice")
        if not self.arch.enabled:
            self.arch.targets = {s: set() for s in self.deps}
        self.arch.apply(self)
        # For SINGLE_APP a second independent UI demonstration must not bypass the first.
        if not self.arch.enabled and self.human_mode == "RISK_BASED":
            ui = [sid for sid in self.order if "ui" in self.flags[sid]]
            reaches_first = set(ui[:1])
            for sid in self.order:
                if self.deps[sid] & reaches_first:
                    reaches_first.add(sid)
            for sid in ui[1:]:
                require("human" in self.flags[sid] or sid in reaches_first,
                        "Depend on the first interface or flag human")
        milestones(text, self)
        self.gates = self.human_gates()
        release = table(text, "Release", "Checks CI")
        require(len(release) == 1, "One Release row required")
        extra, jobs = local_checks(release[0][0]), names(release[0][1])
        self.unique(extra, explicit)
        explicit.update(extra)
        all_jobs.update(self.arch.jobs("release", jobs))
        require(not explicit & omitted, "An explicit check cannot be inapplicable")
        require((self.mode == "RELEASE") == bool(all_jobs),
                "RELEASE requires named CI jobs. LOCAL cannot have required remote jobs.")
        final = (FINAL | SECURITY | extra | {"ci." + j for j in all_jobs}) - omitted
        ac_map, included, covered = {}, set(), set()
        self.trace = {}
        traced, locators = set(), {}
        for item, source, req, ac, sid in table(text, "Coverage", "Item Source REQ AC Slice"):
            require(re.fullmatch(r"B-\d{2,}", item) and source != "-", "Invalid obligation " + item)
            require(gates.meaningful(source) and locators.setdefault(item, source) == source,
                    "Missing or conflicting source " + item)
            self.trace.setdefault(item, []).append([req, ac, sid])
            traced.add(item)
            final.add(item)
            if sid == "OUT":
                require(req == ac == "-" and item not in self.out, "Invalid exclusion " + item)
                require(source.startswith("OUT: ") and len(source[5:]) >= 8 and source[5:] in original,
                        "OUT needs an exact authorizing quote from the brief or approved changes")
                self.out.add(item)
                continue
            require(sid in self.evidence, "Unknown slice for " + item)
            require(re.fullmatch(r"REQ-\d{2,}", req) and re.fullmatch(r"AC-\d{2,}", ac),
                    "Missing or invalid REQ/AC for " + item)
            require(ac_map.setdefault(ac, (req, sid)) == (req, sid), "Conflicting AC " + ac)
            traced.update((req, ac))
            covered.add(sid)
            included.add(item)
            self.evidence[sid].add(ac)
        require(not self.out & included, "An obligation is both excluded and required")
        require(covered == deps.keys(), f"Slices missing ACs {sorted(deps.keys() - covered)}")
        declared = set(re.findall(r"\b(?:B|REQ|AC)-\d{2,}\b", original)) | set(definitions.get("ids", []))
        require(declared <= traced, "Unmapped source IDs " + str(sorted(declared - traced)))
        if definitions.get("ids"):
            require(traced <= set(definitions["ids"]), "Missing IDs in requirements")
        self.locators = {k: v[5:] if k in self.out else v for k, v in locators.items()}
        for item, quote in self.locators.items():
            require(quote in original, "Expected exact brief or approved-change quote for " + item)
        self.exclusions = {}
        references = set()
        if self.out or re.search(r"^## Exclusions", text, re.M):
            for item, actor, reference, quote in table(text, "Exclusions", "Item Actor Reference Quote"):
                require(item in self.out and item not in self.exclusions
                        and gates.decision_ref(reference, self.testers.get(actor)) and quote == self.locators[item],
                        "Verify independent exclusion authority for " + item)
                require(reference.casefold() not in references, "Duplicate exclusion decision")
                references.add(reference.casefold())
                self.exclusions[item] = actor, reference
            require(self.out == self.exclusions.keys(), "Missing explicit exclusion authority")
        self.original = original
        self.unanchored = []
        # Mark exact spans only. A hit anywhere in a sentence never covers its other words.
        spans = list(self.locators.values())
        self.context = {}
        if re.search(r"^## Context$", text, re.M):
            for quote, reason in table(text, "Context", "Excerpt Basis"):
                require(quote in original and quote not in self.context and gates.meaningful(reason)
                        and len(reason) >= 10, "Explain each non-obligation excerpt")
                self.context[quote] = reason
            spans.extend(self.context)
        for i, line in enumerate(original.splitlines(), 1):
            rest = list(line)
            for quote in spans:
                pos = line.find(quote)
                while pos != -1:
                    rest[pos:pos+len(quote)] = " " * len(quote)
                    pos = line.find(quote, pos + len(quote))
            if re.search(r"\w", re.sub(r"\b(?:and|or)\b", "", "".join(rest), flags=re.I)):
                self.unanchored.append(i)
        self.evidence["release"] = final.union(self.arch.final, *self.evidence.values())
        jobs = {(s, k) for s in self.order for k in self.evidence[s] if k.startswith("ci.")}
        self.commands = {}
        if re.search(r"^## Test targets$", text, re.M):
            for target, command in table(text, "Test targets", "Check Command"):
                require(target not in self.commands and gates.meaningful(command)
                        and len(command) >= 3, "Duplicate or missing test command")
                self.commands[target] = command
        self.needs = {k: jobs for k in self.evidence["release"] if k.startswith("ci.")}
        if re.search(r"^## CI order$", text, re.M):
            seen = set()
            for job, needs in table(text, "CI order", "Job Needs"):
                require(job in self.needs and job not in seen, "Duplicate or unknown final job " + job)
                seen.add(job)
                edges = [] if needs == "-" else [tuple(x.strip().split(":")) for x in needs.split(",")]
                require(len(edges) == len(set(edges)) and set(edges) <= jobs, "Unknown or duplicate CI dependency")
                self.needs[job] = set(edges)

    @staticmethod
    def unique(checks, explicit):
        reserved = BASE | FINAL | SECURITY | {"visual", "accessibility"}
        conflicts = {x for x in checks if x in reserved or x in explicit}
        require(not conflicts and all(x == x.lower() for x in checks),
                "Use unique lowercase local check IDs, reserved or repeated " + str(sorted(conflicts)))

    def human_gates(self):
        gates = {"release": "final product"}
        seen_ui = set()
        first_run = next((s for s in self.order if "journey" in self.flags[s]), None)
        if not first_run:
            first_run = next((s for s in self.order if s != "S-00" and
                              "setup" not in self.flags[s]), None)
        if self.human_mode == "MILESTONE":
            require(any("milestone" in tags for tags in self.flags.values()),
                    "MILESTONE needs a milestone flag on each planned checkpoint")
        for sid in self.order:
            flags = self.flags[sid]
            reasons = []
            if "human" in flags:
                reasons.append("explicit requirement")
            if self.human_mode == "EVERY_SLICE":
                reasons.append("every slice")
            if self.human_mode == "MILESTONE" and "milestone" in flags:
                reasons.append("milestone")
            if self.human_mode == "RISK_BASED":
                if self.risks[sid] == "HIGH":
                    reasons.append("high risk")
                if sid == first_run:
                    reasons.append("first runnable journey")
                if "ui" in flags:
                    targets = self.arch.ui[sid] if self.arch.enabled else {""}
                    for app in sorted(targets - seen_ui):
                        reasons.append("first interface" + (" " + app if app else ""))
                    seen_ui.update(targets)
                reasons.extend(sorted(flags & RISK_FLAGS))
            if reasons:
                gates[sid] = ", ".join(reasons)
        return gates

    def expected(self, scope, candidate, cache=None):
        require(scope in self.evidence, "Unknown scope " + scope)
        require(self.testers, "Set Testers before verification")
        require(re.fullmatch(r"v64-[a-f0-9]{64}", candidate), "Supply a v6.4 candidate from candidate command")
        require(candidate == inputs.candidate(self.arch, scope, cache),
                "RECHECK_REQUIRED / candidate does not match the current manifest for " + scope)
        return self.evidence[scope]

    def draft(self, scope, candidate, template, inputs="-", chain="-", cache=None):
        rows = [f"| {key} | BLOCKED | Awaiting evidence |"
                for key in sorted(self.expected(scope, candidate, cache))]
        prefix = [f"# Verification report for {scope}", "", "Scope = " + scope,
                  "Candidate = " + candidate, "Mode = " + self.mode, "Plan = " + self.fingerprint,
                  "Inputs = " + inputs, "Chain = " + chain, "Proof = -", ""]
        if self.arch.enabled:
            prefix.extend([self.arch.summary(scope), "", "Manifest = docs/candidates/" + scope + ".json", ""])
        prefix.extend(["Completed = -", "", "## Evidence", "", "| Check | Result | Evidence |",
                       "| --- | --- | --- |"])
        tail = gates.draft_tail(template, self, scope, candidate)
        return "\n".join(prefix + rows + ["", tail]) + "\n"

    def check_evidence(self, scope, candidate, report, cache=None):
        for key, value in (("Scope", scope), ("Candidate", candidate), ("Mode", self.mode),
                           ("Plan", self.fingerprint)):
            require(field(report, key) == value, "Mismatched or stale " + key)
        self.expected(scope, candidate, cache)
        return gates.verify(self, scope, candidate, report)


@dataclass
class Result:
    code: int
    summary: str
    candidate: str = ""
    usable: bool = False
    can_test: bool = False
    chain: str = ""
    cleared: datetime = None
    ci_at: datetime = None
    jobs: dict = None
    ci_link: str = ""


def prerequisite_ids(plan, scope, results):
    return ",".join(s + "@" + results[s].candidate for s in sorted(plan.deps[scope])) or "-"


def prerequisite_chain(plan, scope, results):
    parents = sorted(plan.deps[scope])
    if scope == "release":
        return inputs.digest([(s, results[s].chain, results[s].ci_link) for s in parents])
    return inputs.digest([(s, results[s].chain) for s in parents]) if parents else "-"


def ci_identity(report):
    jobs = gates.read_rows(report, "Jobs")
    times = {r[0]: gates.utc(r[2]) for r in jobs if r[2] != "-"}
    refs = {row[-1] for row in jobs}
    return times, inputs.digest([jobs, [r for r in gates.read_rows(report, "Sources") if r[0] in refs]])


def evaluate(plan, docs, target=None, index=None, cache=None):
    index = index or ledger.index(plan)
    cache = inputs.Scan() if cache is None else cache
    plan.scan = cache if isinstance(cache, inputs.Scan) else None
    results = {}
    try:
        holds, log = recovery.read(plan)
        rows = [r for entries in log.values() for r in entries]
        if rows or plan.registry.sequence:
            if inputs.digest(rows) != plan.registry.legacy:
                for s in set(log) | {row[0] for row in plan.registry.imported.values()}:
                    holds[s].append("Unregistered recovery change. Restore or migrate")
            else:
                holds.clear()
        for s in plan.evidence:
            holds[s].extend(plan.registry.holds(s))
    except (OSError, ValueError) as exc:
        holds = {s: [str(exc)] for s in plan.evidence}
    subset = ancestors(plan.deps, target) if target else None
    for scope in plan.order + ["release"]:
        if subset and scope not in subset:
            continue
        blocked = sorted(s for s in plan.deps[scope] if not results[s].usable)
        errors = ["WAITING FOR " + ", ".join(blocked)] if blocked else []
        errors.extend(holds.get(scope, []))
        errors.extend(index.errors.get(scope, []))
        if scope in index.missing:
            errors.append(index.missing[scope])
        candidate, state, ci = "", None, ""
        try:
            if scope not in index.reports:
                if index.issues.get(scope):
                    errors.append("HOLD / carry findings " + ", ".join(sorted(index.issues[scope])))
                results[scope] = Result(1, " / ".join(errors) or "ELIGIBLE / no saved report")
                continue
            report = index.reports[scope]
            candidate = field(report, "Candidate")
            require(re.fullmatch(r"v64-[0-9a-f]{64}", candidate), "Invalid candidate")
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            index.holds.add(scope)
            pending_label = WAITING if WAITING in index.reports.get(scope, "") else "-"
            results[scope] = Result(1, f"HOLD / human UNKNOWN / {pending_label} / {exc}")
            continue
        try:
            state = human_state(report, scope, candidate, plan.testers)
            if state in {WAITING, "STALE", APPROVED}:
                index.holds.add(scope)
        except ValueError as exc:
            index.holds.add(scope)
            state = "UNKNOWN" + (" / " + WAITING if WAITING in report else "")
            errors.append(str(exc))
        try:
            code, ci = plan.check_evidence(scope, candidate, report, cache)
            completed = gates.utc(field(report, "Completed"))
            require(field(report, "Chain") == prerequisite_chain(plan, scope, results),
                    "RECHECK_REQUIRED / dependency verification changed")
            jobs = [gates.utc(r[2]) for r in gates.read_rows(report, "Jobs") if r[2] != "-"]
            invalid = [r for r in index.events.get(scope, []) if r[2] in RETURNED]
            if invalid and completed > gates.utc(invalid[-1][4]):
                require(index.invalidated.get(scope) == invalid[-1],
                        "Archive invalidated report before retesting")

            if not blocked:
                for parent in sorted(plan.deps[scope]):
                    prior = results[parent]
                    require(completed > prior.cleared, "Verification must follow " + parent)
                    if scope == "release":
                        require(prior.code != 3, "Required slice CI pending " + parent)
                        require(not prior.ci_at or completed > prior.ci_at, "Release predates CI " + parent)

                if scope == "release":
                    starts = plan.proof[scope]["starts"]
                    for job, needs in plan.needs.items():
                        for parent, key in needs:
                            require(gates.utc(starts[job]) > results[parent].jobs[key],
                                    f"{job} must start after {parent}:{key}")
            if not blocked:
                lifecycle.validate(plan, scope, report, results, index)
            require(field(report, "Inputs") == prerequisite_ids(plan, scope, results),
                    "RECHECK_REQUIRED / dependency candidate changed")
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            errors.append(str(exc))
            code = 1
            ci = "CI PENDING" if re.search(r"^\| ci\..*? \| PENDING \|", report, re.M) else "CI unconfirmed"
        if state == "STALE" and index.events.get(scope):
            errors.append("STALE " + index.events[scope][-1][2] + " / reconcile prior candidate")
        if errors:
            label = f"HOLD / {' / '.join(errors)} / {ci} / human {state or '-'}"
            results[scope] = Result(1, label, candidate)
            continue
        if state in RETURNED and code == 3 and (scope == "release" or scope in plan.blocking):
            results[scope] = Result(1, state + " / " + ci, candidate)
            continue
        if code == 3 and (scope == "release" or scope in plan.blocking):
            results[scope] = Result(3, ci + " / human " + (state or "-") + " / no approval usable", candidate)
            continue
        guide_text = ""
        if state in {WAITING, APPROVED}:
            try:
                guide_text = saved_guide(plan, docs, scope, candidate)
                if state == APPROVED:
                    require(index.events[scope][-1][3] == recipient(plan, guide_text),
                            "Reply must come from selected tester")
                ready = gates.binding(plan, scope, report, guide_text, log[scope])
                checked = human_state(report, scope, candidate, plan.testers, ready)
                if checked != state:
                    results[scope] = Result(4, f"{state} / STALE readiness, invalidate and re-request / {ci}", candidate)
                    continue
            except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
                results[scope] = Result(1, f"HOLD / {state} / {exc} / {ci}", candidate)
                continue
        if state in RETURNED:
            latest = gates.read_rows(report, "Human testing")[-1]
            fresh = (gates.utc(field(report, "Completed")) > gates.utc(latest[4])
                     and plan.proof[scope]["after"] == inputs.digest(latest))
            reason = " / retested" if fresh else " / reverify before re-request"
            results[scope] = Result(1, state + reason + " / " + ci, candidate, can_test=fresh)
        elif ((scope in plan.gates or scope in index.invalidated) and state != APPROVED) or state in {WAITING, "STALE"}:
            stage = state or "AI_VERIFIED / human test required"
            results[scope] = Result(4, stage + " / " + ci, candidate, can_test=not state)
        else:
            label = state or "AI_VERIFIED"
            if scope == "release":
                label += " / independently confirm human and evidence sources"
            cleared = gates.utc(index.events[scope][-1][4]) if state == APPROVED else completed
            bound = ready if state == APPROVED else gates.binding(plan, scope, report, "", log[scope])
            revision = inputs.digest([bound, index.events[scope]])
            times, ci_link = ci_identity(report)
            results[scope] = Result(code, label + " / " + ci, candidate, usable=True,
                                    chain=revision, cleared=cleared, ci_at=max(jobs, default=None),
                                    jobs=times, ci_link=ci_link)
    return results


def guide_data(plan, scope):
    parts = {scope}
    if scope == "release" or "milestone" in plan.flags.get(scope, set()):
        parts = ancestors(plan.deps, scope)
    acs = {x for s in parts for x in plan.evidence[s] if x.startswith("AC-")}
    suffix = ""
    if plan.arch.enabled:
        targets = ", ".join(sorted({a for s in parts for a in plan.arch.ui[s]})) or "none"
        suffix = "\n\n" + plan.arch.summary(scope) + "\n\nInterfaces to exercise — " + targets
    return acs, suffix


def recipient(plan, text):
    headings = re.findall(r"^## Reply.*$", text, re.M)
    matches = [a for a, channel in plan.testers.items() if headings == [f"## Reply as {a} via {channel}"]]
    require(len(matches) == 1, "Check guide tester and channel")
    return matches[0]


def validate_guide(plan, scope, candidate, text, filled):
    acs, suffix = guide_data(plan, scope)
    require(text.startswith(f"# Please test {scope} · {candidate}\n") and
            "**Why this checkpoint matters** — " + plan.gates.get(scope, "explicit request") + "\n" in text
            and text.rstrip().endswith(suffix) and not re.search(r"{{|}}", text), "Guide identity or reason missing")
    for label in ("What changed", "Time needed", "Verified environment", "Start", "Test data",
                  "Failure and recovery", "Evidence and shutdown"):
        values = re.findall(r"^\*\*" + label + r"\*\* — (.+)$", text, re.M)
        require(len(values) == 1 and values[0].strip() and (not filled or gates.meaningful(values[0])),
                "Incomplete guide field " + label)
    recipient(plan, text)
    require(len(re.findall(r"(?m)^- [`](?:APPROVE|CHANGES|REJECT) ", text)) == 3,
            "Incomplete or ambiguous reply options")
    for token in ("APPROVE", "CHANGES", "REJECT"):
        detail = r" — [^`\n]+" if token != "APPROVE" else ""
        reply = rf"^- `{token} {scope} {candidate}{detail}`$"
        require(len(re.findall(reply, text, re.M)) == 1, "Missing or ambiguous reply " + token)
    rows = table(text, "Try these steps", "Criterion Action Expected")
    require(len(rows) == len(acs) and {r[0] for r in rows} == acs, "Guide criteria mismatch")
    if filled:
        require(all(gates.meaningful(x) for r in rows for x in r[1:]) and not re.search(r"\[[^\n]*\]", text),
                "Complete all guide placeholders")
    return text


def saved_guide(plan, docs, scope, candidate):
    path = inputs.inside(docs, f"human-tests/{scope}-{candidate}.md")
    return validate_guide(plan, scope, candidate, path.read_text(encoding="utf-8-sig"), True)


def guide(plan, docs, scope, candidate, tester=None):
    if tester is None and len(plan.testers) == 1:
        tester = next(iter(plan.testers))
    require(tester in plan.testers, "Select one authorized --tester alias")
    acs, suffix = guide_data(plan, scope)
    lines = [f"| {ac} | [action] | [observable result] |" for ac in sorted(acs)]
    template = inputs.inside(docs, "human-test-template.md").read_text(encoding="utf-8-sig")
    require(template.count("{{rows}}") == template.count("{{reason}}") == 1
            and template.count("{{scope}}") == template.count("{{candidate}}") == 4, "Invalid guide template")
    text = (template.replace("{{scope}}", scope).replace("{{candidate}}", candidate)
            .replace("{{reason}}", plan.gates.get(scope, "explicit request"))
            .replace("{{tester}}", tester).replace("{{channel}}", plan.testers[tester])
            .replace("{{rows}}", "\n".join(lines))).rstrip() + suffix + "\n"
    require(recipient(plan, text) == tester, "Incorrect guide recipient")
    return validate_guide(plan, scope, candidate, text, False)


def main(argv=None, docs=DEFAULT_DOCS):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", choices=("multi-app", "distributed"),
                        help="Read a bundled plan instead of project documents")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("plan", help="Validate the plan and list checks and human gates")
    status = sub.add_parser("status", help="Show current dependencies, evidence and human decisions")
    status.add_argument("--brief", action="store_true", help="Hide cleared scopes and shorten candidate IDs")
    freeze = sub.add_parser("freeze", help="Print a content manifest for approved inputs")
    freeze.add_argument("scope")
    freeze.add_argument("--environment", required=True)
    freeze.add_argument("--repo", action="append", default=[], metavar="ALIAS=RELATIVE_PATH")
    for action, help_text in (("manifest", "Print an input manifest template"),
                              ("candidate", "Validate a saved manifest and print its candidate ID")):
        sub.add_parser(action, help=help_text).add_argument("scope")
    sub.add_parser("impact", help="Trace declared consumers").add_argument("component")
    for action, help_text in (("draft", "Print a report draft"),
                              ("packet", "Print a blocked JSON packet"),
                              ("collect", "Validate a populated JSON packet from stdin and print its report"),
                              ("check", "Check a saved report"),
                              ("ready", "Validate the filled guide and print the request binding"),
                              ("guide", "Print the human test outline for a verified candidate")):
        command = sub.add_parser(action, help=help_text)
        command.add_argument("scope", help="Slice ID or release")
        command.add_argument("candidate", help="Independently verified ID for the tested inputs")
        if action == "guide":
            command.add_argument("--tester", help="Authorized alias, required if several are listed")
    args = parser.parse_args(argv)
    if args.example:
        if args.action not in {"plan", "status", "impact", "manifest"}:
            parser.error("Examples support plan, status, impact and manifest only")
        docs = Path(__file__).resolve().parent / "examples" / args.example
    try:
        require(not docs.is_symlink(), "Linked docs root")
        monitored = args.action in {"status", "draft", "packet", "collect", "check", "guide", "ready"}
        before = inputs.coordination_state(docs) if monitored else None

        def stable():
            require(before == inputs.coordination_state(docs), "Records changed during evaluation")

        plan = Plan(docs)
        if args.action == "freeze":
            require(plan.testers, "Set Testers before freeze")
            data = inputs.freeze(plan.arch, args.scope, args.environment, args.repo)
            print(json.dumps(data, indent=2, sort_keys=True))
            return 0
        if args.action in {"manifest", "candidate", "impact"}:
            if args.action == "impact":
                print(plan.arch.impact(args.component))
            elif args.action == "manifest":
                print(json.dumps(plan.arch.template(args.scope), indent=2, sort_keys=True))
            else:
                print(plan.arch.candidate(args.scope))
            return 0
        if args.action == "plan":
            if plan.unanchored:
                print("REVIEW / source lines with unanchored text (overview then changes)", plan.unanchored)
            print("Architecture", plan.arch.mode, "/ Platform engineer", plan.platform)
            print("Delivery", plan.mode, "/ Human testing", plan.human_mode)
            for scope in plan.order + ["release"]:
                if plan.arch.enabled:
                    print(plan.arch.summary(scope))
                print(scope, "/ Human gate", plan.gates.get(scope, "none"), "/",
                      ", ".join(sorted(plan.evidence[scope])))
            return 0
        target = getattr(args, "scope", None)
        require(not target or target in plan.evidence, "Unknown scope")
        index = ledger.index(plan)
        cache = inputs.Scan()
        results = evaluate(plan, docs, target, index, cache)
        if args.action == "status":
            cache.finish()
            stable()
            for notice in index.notices:
                print(notice)
            for scope, result in results.items():
                if args.brief and not result.code and scope != "release":
                    continue
                print(scope, (result.candidate[:16] if args.brief else result.candidate) or "-", result.summary)
            return 0
        scope, candidate = args.scope, args.candidate
        plan.expected(scope, candidate, cache)
        if args.action != "collect":
            cache.finish()
        stable()
        result = results[scope]
        if args.action in {"draft", "packet", "collect"}:
            require(not list(plan.registry.holds(scope)), "Reconcile recovery hold before drafting")
            plan.registry.check_legacy()
            require(all(results[s].usable for s in plan.deps[scope]), result.summary)
            require(scope not in index.holds and not index.errors.get(scope),
                    "Reconcile outstanding requests or identity conflicts before drafting" +
                    "".join(" / " + reason for reason in index.errors.get(scope, ())))
            require(scope != "release" or all(results[s].code == 0 for s in plan.order),
                    "Await all mandatory CI before release")
            template = inputs.inside(docs, "verification-template.md").read_text(encoding="utf-8-sig")
            versions = prerequisite_ids(plan, scope, results)
            draft = plan.draft(scope, candidate, template, versions, prerequisite_chain(plan, scope, results), cache)
            if index.issues.get(scope):
                rows = "".join(f"| {key} | {severity} | OPEN | - | - |\n"
                               for key, severity in sorted(index.issues[scope].items()))
                draft = draft.replace("\n\n## Human testing", "\n" + rows + "\n## Human testing")
            history = index.events.get(scope, [])
            if not history:
                history = index.resume.get((scope, candidate), [])
                require(not history or history[-1][2] in RETURNED,
                        "Restore prior decision and invalidate before reusing this candidate")
            if history:
                require(history[-1][1] == candidate, "Archive reconciled prior candidate before replacement")
                draft += "".join("| " + " | ".join(row) + " |\n" for row in history)
            stable()
            if args.action == "packet":
                print(json.dumps(receipts.packet(draft), indent=2))
            elif args.action == "collect":
                data = json.load(sys.stdin, object_pairs_hook=inputs.unique_object)
                report = receipts.collect(plan, draft, data, cache)
                stable()
                current = Plan(docs)
                require(current.fingerprint == plan.fingerprint, "Plan changed during import")
                preview = ledger.index(current, (scope, report))
                verdict = evaluate(current, docs, scope, preview, cache)[scope]
                require(verdict.code in {0, 3, 4} or verdict.can_test, verdict.summary)
                cache.finish()
                stable()
                print(report, end="")
            else:
                print(draft, end="")
            return 0
        if not result.candidate:
            print(result.summary)
            return result.code
        require(candidate == result.candidate, "RECHECK_REQUIRED / mismatched candidate")
        if args.action == "ready":
            require(result.can_test and plan.testers, "No authorized request available / " + result.summary)
            report = index.reports[scope]
            ready = gates.readiness(plan, scope, report, saved_guide(plan, docs, scope, candidate))
            stable()
            print(ready)
            return 0
        if args.action == "guide":
            require(result.can_test, "Guide unavailable / " + result.summary)
            text = guide(plan, docs, scope, candidate, args.tester)
            stable()
            print(text, end="")
            return 0
        print(result.summary)
        return result.code
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, IndexError) as exc:
        if args.action == "status":
            print("Human state UNKNOWN / reconcile all open requests")
            try:
                for old, path, record in ledger.files(docs):
                    if WAITING in record:
                        print(path.relative_to(docs), WAITING, "history present / unverified")
            except (OSError, ValueError, RuntimeError):
                print("Unreadable record tree. Reconcile all scopes.")
        print("HOLD /", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
