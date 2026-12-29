# V6.4.1 record checker

Run from the authorized coordination root with Python 3.9+ and the standard library.
Use `python -B tools/codex_workflow/check.py` for every subcommand below. It reads local
files and prints results. It never runs product commands, edits a report, contacts CI
or decides acceptance. Keep the Python modules together. Check independently that
every log, repository, tester, decision and environment is genuine and in scope.

Start with [the v6.4 record sequence](protocol.md). The separate proof utility writes
only when explicitly asked to register an issue, retain a snapshot or seal JSON.

## 1. Validate the plan

Replace the product questionnaire. Start a plan from docs/plan-template.md, replace
the samples and remove the Template line. Keep exactly one setting per line. For
example, `Testers = owner@chat,lead@ticket` records approved aliases and channels.
A plan without testers or exclusions can be inspected. Specify real authorized aliases before
the first freeze. Keep canonical outer pipes, headings and columns, one line per row,
no inline pipes or blank cells. Use a dash for empty lists. Save as UTF-8.

- `plan` shows dependency order, risk-derived evidence and human gates. Resolve
  every discrepancy with the brief and the actual diff. A syntactically valid plan
  may still omit a requirement. Review the independent QA inventory before release.
- Map each B ID to one exact single-line excerpt from the overview or approved changes and every included AC to its REQ and slice.
  If docs/requirements.md lists IDs, its B, REQ and AC inventory must agree with
  Coverage. All such IDs in the overview or docs/approved-changes.md must be mapped.
  For OUT use `OUT: Export is excluded.` only if that exact sentence authorizes the
  exclusion in those sources. Add one matching Exclusions row from the template,
  with the authorizing tester, unique channel:conversation:message and the same quote
  without the OUT prefix. Confirm the direct decision and its meaning yourself.
  Resolve all unanchored lines. Exact text coverage alone cannot establish meaning. Preserve the full source for the independent release QA pass.
- Use distinct lowercase extra check IDs. Built-ins, AC-, B-, REQ-, comp., platform.,
  system., contract. and ci. are reserved. Component checks are suffixes. Keep CI
  aliases consistent across slices when the *same* job reruns. For every milestone
  flag supply one row under `## Milestones`, even outside MILESTONE mode.

| Checkpoint | Members |
| --- | --- |
| S-02 | S-01,S-02 |

The endpoint depends on all other members. Work downstream of a member must pass
through the checkpoint unless it is itself a prerequisite of that checkpoint.
Use [the architecture guide](../../docs/workflow/architecture.md) for Targets and
[verification](../../docs/workflow/verify.md) for independent roles and CI.
For a read-only example, run `--example distributed plan`, `--example multi-app impact api`,
`--example distributed manifest release` or `--example multi-app status`.

## 2. Preserve recovery state

On a new build copy docs/recovery-template.md to docs/recovery.md and docs/retained-template.txt to docs/retained.txt once. If it ever
goes missing, recover the authoritative log. Never recreate it to clear a hold.
Keep the log separate from changing product inputs. Use docs/progress.md as an index.
Transfer any legacy open issues before adding `RecoveryLog = docs/recovery.md`.

Run dispatch.py migrate once to import the legacy log. Treat recovery.md as frozen.
Use dispatch.py inspect for current reservations, stop evidence, failures and spent attempts.
The journal is authoritative for new actions. Only the coordinator writes it. Use
[the record sequence](protocol.md) for ticket, close, fail, interrupt and triage.
Preserve docs/state and private backups. A lost worker needs an observed stop before
resumption or replacement. The repair limit is three per stable issue and cause.
Never reset the file, rename a finding or drop archived evidence to release a hold.

## 3. Freeze actual inputs

Stop writers. Review all included paths and approved roots. Prepare a clean, immutable,
sanitized copy per scope. Include source, tests, README, assets, setup, lockfiles,
configuration examples, build inputs, contract dependencies and untracked work.
Confirm copies against the authorized originals including dirty files. Keep outputs
and secrets outside. Place copies in .workflow-inputs/ under the coordination root
or use another approved in-root path. Reserve different directories per repository.
For external repositories bring approved exports inside the root. Do not follow links,
change permissions, fetch or open external paths. Missing access holds affected work.

```sh
python -B tools/codex_workflow/check.py manifest S-01
python -B tools/codex_workflow/check.py freeze S-01 --environment runtime-42 --repo project=.workflow-inputs/S-01
python -B tools/codex_workflow/check.py freeze release --environment runtime-51 --repo sales=.workflow-inputs/release/orders --repo logistics=.workflow-inputs/release/worker
```

The last two lines illustrate alternatives. Supply a real immutable runtime and
configuration ID. Check it on every run. `manifest` prints the expected keys.
`freeze` computes a complete JSON record from local bytes. With SINGLE_APP the
alias is project and the default directory is the current project root. Use that
default only for a stable tree. Later edits invalidate every scope pointing there.
Keep each earlier slice frozen so ongoing work can proceed on a separate tree.

Store the printed JSON in docs/candidates/S-01.json, replacing the filename for
other scopes. Save only after successful generation. Archive older copies, reports,
logs and guides under docs/history/ with the old identifier and timestamp. Use a
temporary file and atomic rename for updates. Keep each prior decision intact.
Never redirect into a file still needed by a command.

- Roots are relative to the project. The snapshot covers sorted repo aliases and
  SHA-256 hashes of relative paths, executable bits and file contents. A component
  defaults to its complete repository digest. Where necessary replace repository
  and component labels with independently verified immutable revisions before use.
  Do not alter the generated snapshot. Contract versions must match the registry.
- The scanner omits .git, .codex-graph, graphify-out, .workflow-inputs, __pycache__,
  .pytest_cache, .mypy_cache, .ruff_cache, .venv and node_modules directories by
  name. It omits docs/reports, docs/candidates, docs/human-tests, docs/history,
  docs/state, docs/proofs directories and the docs/progress.md, docs/recovery.md and docs/retained.txt files at each input root. Other regular files with cache names are hashed. A .git file requires staging a clean export. Keep product inputs out
  of these reserved locations. Stage required generated dependencies in an included
  path and pin the environment. Sensitive filename checks are only a backstop.
- `candidate S-01` rehashes the files, validates JSON and prints v64- followed by
  the canonical manifest digest. A plan hash also binds brief, plan, present design,
  requirements, test-plan, contracts, UX, threat-model, approved changes, environment
  and compatibility records plus applicable catalogs and specifications. A change
  requires reconciliation. Commands cache a root only within one evaluation pass.
  Keep writers stopped. CLI evaluation hashes each root once, then rechecks membership, mode, identity, size and timestamps on POSIX. Windows uses a second hash pass. Set CODEX_WORKFLOW_REHASH=1 for a second full read on coarse clocks, network volumes or uncertain filesystems. Never treat the scan as an atomic snapshot. A frozen copy proves nothing about an evolving working tree.

## 4. Record evidence

Run `draft S-01 ID` with the full measured ID. Archive the prior report before atomically installing output at docs/reports/S-01.md.
Replace every blocked row with the actual result as it arrives. Use release for the
integrated report. Preserve the head, exact headings, Inputs, Chain and all previous events
for that candidate. Keep findings, retries and failed records when archiving. The
report has a deliberately closed format. Put detailed narrative, commands, impact,
role activity, exclusions, version matrices, ECC use, screenshots and links in a
companion record under docs/reports/. Optionally use [packet and collect](receipts.md) for typed handoffs. Inspect each referenced result before clearing it.

| Section | Completion rule |
| --- | --- |
| Evidence | Exactly one row per generated ID. PASS requires an observation. Only approved exclusions use OUT OF SCOPE. Only required CI can be PENDING. FAIL, BLOCKED and unexpected skips hold work |
| Runs | Each tests or comp.ID.tests row names the same source as Evidence. Give positive discovered and executed counts that match, zero failures and zero skips in the required set |
| Jobs | One row per required job. Match candidate and source. Use UTC completion for PASS and a dash when pending. Bind each to the real external run |
| Assignments | One unique ID and distinct actor per actual assignment. Use build for writers and verify for fresh reviewers. Preserve full integrated candidate and ACs. Add split writers as needed. Populate owned and changed paths as comma lists, or dash for no files. Record only changes within the authorization. Give every writer a distinct source. If Changed is a dash, start its Method with `no-change ` and state the verified contribution. Match the platform.engineer source to its required platform assignment. Use a distinct real thread alias per reviewer across the project. Each reviewer has empty paths, all ACs and the same source as its Evidence row. Combined implementation and independent test coverage must each include all assigned ACs |
| Sources | Replace the blank row with one entry per distinct referenced ID. Use a specific method, a closed observation per [protocol](protocol.md), immutable record ID and typed Outcome. Use PASS for validated observations, PENDING only for a source used solely by pending jobs. FAIL or BLOCKED always holds. Use distinct verdict record IDs even if reviewers consult the same command log. Use one command for multiple checks only if every outcome is distinguishable. Keep separate reviewer judgments. Map locator IDs to immutable sanitized artifacts in the companion record |
| Inventory | At release only, reconcile each B with the fresh QA actor, its exact agreed quote without OUT prefix and the corresponding Evidence source. Link the original independent inventory via overview. Any uncovered outcome holds delivery |
| Findings | Empty only if none. Preserve every issue. Provide severity LOW, MEDIUM, HIGH or CRITICAL. Only RESOLVED with distinct assignment sources for resolution and independent retest clears a row. Bind both records to the issue in Proof |
| Human testing | Append events as described below. Never generate an approval |

IDs use ASCII letters, numbers, dot, underscore and hyphen, starting alphanumeric.
Source and record IDs use 3–128 characters with a nonnumeric component. Use a short
alias instead of pasting a URL or log. An example Sources row for a real observation
would look like `| run-17 | pytest tests/cart | 8 of 8 passed | logs-17 | PASS |`.
For each completed CI execution the result, typed outcome and observation must agree
across the installed report, archives and any proposed replacement. Use a genuinely
new attempt and distinct evidence after a failure. Include the latest applicable receipt
for every changed writer. The checker also compares journaled baselines for omitted
repositories against the frozen files.

Keep actual observations in the immutable record. Only encode verified results. Put detailed failure history
in the linked log and Findings. Do not reword an actual conflict into a pass.

Set Completed to the actual UTC time after verification and any blocking CI, using
YYYY-MM-DDTHH:MM:SSZ. Every downstream Completed must strictly follow prerequisite verification and
applicable approval. Blocking CI must also follow prerequisites and finish no later
than Completed. Nonblocking slice CI can finish after a decision, but must pass before
integrated release. Then request and reply must be strictly later in order. Same-second
ties across required milestones need a new verifiable sequence. Keep unconfirmed times on hold.

## 5. Decide and resume

1. Run `check S-01 ID`. Investigate every discrepancy. For a required gate with exit
   4, use `guide S-01 ID`. Specify `--tester ALIAS` when several are listed. Fill every bracketed field and step in its outline. Save as
   docs/human-tests/S-01-ID.md. Preserve scope, candidate, reason, reply options and
   AC rows. Give tested commands, reset, failure and recovery instructions.
2. Run `ready S-01 ID` before presenting it. Require success. Append the request and run dispatch.py remember SCOPE. Use
   actor coordinator, state AWAITING_HUMAN_TEST and the exact ready-v4-TESTER- binding returned by ready as Reference.
   The digest binds the report, scoped recovery events and filled guide. Nonblocking
   slice CI may finish separately. A new failure always holds work. Present the guide
   to the authorized tester. Run status to check that the request remains visible.
3. Confirm the exact reply in its real authorized channel before recording HUMAN_APPROVED,
   CHANGES_REQUESTED or HUMAN_REJECTED. Use the tester alias and a unique channel:conversation:message
   reference, for example chat:session-21:msg-124. Keep the namespace stable. Never reuse the same decision for an exclusion, slice, candidate or release. Run dispatch.py remember SCOPE after every appended event. Preserve the original message externally. A local
   row cannot authenticate a person. Missing or uncertain provenance bars acceptance.
4. On stale readiness append RECHECK_REQUIRED by coordinator with a reason ID. After
   revocation, changes or rejection retain the invalidated report, obtain a new linked proof, refresh Completed,
   issue a new guide and request, and obtain a new reply. For changed candidates archive
   the old history separately. Never copy human events to a different version.
5. Repeat `candidate`, `check` and `status` on resume and before handoff. Compare the
   active tree with the tested exports. Use `status --brief` for a short work list.
   Display prefixes never identify a candidate for a decision. Resolve ORPHAN and
   UNKNOWN entries before handoff. Preserve all active and historical reports as Markdown
   under docs/reports/ and docs/history/ respectively. Use the original report heading,
   scope and filename in a dated subdirectory for each archived version. Do not archive
   an open request to hide it. Close it explicitly in its scope first. Chain propagates
   verified parent evidence and decisions transitively. A changed shared plan invalidates
   every scope. For isolated product edits keep other frozen roots and plans unchanged.

| Exit | Meaning |
| --- | --- |
| 0 | Information printed or requested scope structurally eligible. No authorization granted |
| 1 | HOLD, invalid record, failed check, inaccessible input, or blocked prerequisite |
| 2 | CLI usage error |
| 3 | Required CI pending. A nonblocking slice may be usable while it waits |
| 4 | Human gate required, open or stale. Inspect status and reconcile before asking |

Use [human testing](../../docs/workflow/human-testing.md) and the actual source records
for the decision. No checker authenticates job logs, thread identity, source completeness
or human authorization. Even a clean result requires independent verification.
See [Getting started](../../docs/getting-started.md) for offline checks and [Working with Codex](../../docs/using-codex.md) for optional integrations.
