# Recording v6.4 evidence

The coordinator runs these commands from the authorized project root using Python 3.9+.
Use a private directory outside all frozen inputs for scratch files. Commands with
`<` assume a POSIX shell. With PowerShell pipe UTF-8 text from `Get-Content -Raw` or
use a UTF-8-capable editor. Keep the full IDs. Never let multiple writers edit a record.
The [manual](README.md) covers risk, recovery, manifests, guide fields and exit codes.

## Initialize once

Copy docs/recovery-template.md to docs/recovery.md and docs/retained-template.txt to
docs/retained.txt on a new build. Preserve both on resume. Keep the logs and originals
in versioned, backed-up storage. Never create a blank replacement for missing state.
Read-only verification uses disposable copies. check.py prints only. dispatch.py records authorizations and events under docs/state.
proof.py writes only on issue, archive and seal. Use an ordinary local filesystem with
hard-link support for atomic create-only publication. If unavailable, hold publication
and stage records on a supported volume. Check permissions before recording private data.

## Plan and dispatch

Use the plan template. Keep policy lines at column one with exact spelling. Cover the
whole source, including approved changes. Give separate B IDs to distinct obligations
inside one sentence. The checker masks literal excerpts, punctuation and connecting
“and” or “or”. It holds release on uncovered words. Use exact one-line quotes without
pipes. For genuine non-requirement text only, add this optional section to the plan.

```markdown
## Context

| Excerpt | Basis |
| --- | --- |
| Project title | Heading for navigation only |
```

For a pre-build grouping check, declare shared outcome, owner, authorized path-set ID,
environment and rollback boundary. Back each ID with an actual reviewed definition.

```markdown
## Grouping

| Slice | Outcome | Owner | Paths | Environment | Rollback |
| --- | --- | --- | --- | --- | --- |
| S-02 | help | editor | help-files | local-v1 | help-revert |
| S-03 | help | editor | help-files | local-v1 | help-revert |
```

Run `python -B tools/codex_workflow/dispatch.py groups`. This suggests only matching
ungated LOW leaves with identical dependencies, targets and checks and no flags. Check
actual shared authorization, leases, test scope and rollback. Leave separate on doubt.
Before any work, manually merge only eligible rows, transfer every B/REQ/AC link, update
references and remove stale grouping declarations. Compare plan outputs, role triggers,
gates and final evidence sets. Never merge completed scopes or alter existing decisions.

## Reserve work and close returns

Run commands from the coordination root. Use the full tool path in the examples.
Replace capitalized values with actual values. Commands print JSON unless stated.
Inspect the results and stop on any failure. The coordinator is the only journal writer.
Reserve actual permissions outside the tool. The journal cannot grant filesystem access.

1. Pin the exact command for each test check under Test targets. Include tests and each comp.ID.tests. Use one checked result per target even if commands are shared. Confirm authorized repository aliases, contracts, environment, scope, rollback and ownership. Run dispatch.py migrate once to import legacy recovery. Never edit recovery.md afterwards.
2. Confirm prerequisites and status. Assign a unique alias to the actual thread. Register each build or verification ticket before starting it. Record design-only work separately in progress. Each writer uses an approved in-root baseline export with the same relative layout as the final frozen repository. Use a shared unchanged baseline per repository. Stage every required repository. Do not include other exports or operational files inside it.
3. Use dispatch.py ticket SCOPE ROLE BASE LEASE --actor THREAD --repo REPO --root RELATIVE_EXPORT --owned FILES. For SINGLE_APP the alias is project. The default root is the coordination tree. Supply an explicit export for isolation. FILES is an exact comma list, including additions and deletions. Omit --owned for no edits. Narrow a split writer with --criteria AC-02,AC-03. BASE is the verified immutable revision label. The tool seals a file inventory as well. Give separate assignments unique resource leases. Acquire all actual resource rights before work.
4. Inspect actual changes, stop writers, freeze the integrated tree and save its manifest as in the manual. Close each verified contribution with dispatch.py close ID CID RECORD THREAD BASE REPO LEASE CHANGED. Supply the returned identity, real unique verdict record ID, original base, repo, lease and exact changed paths or a dash. For reviewers, BASE is CID and REPO and CHANGED are dashes. The return time is recorded locally. Preserve external completion evidence and submit promptly. Reconcile the union of actual changes with every authorized writer. Same-path work in one repository must be serialized. Confirm untouched repositories and excluded locations independently.
5. After running required automation, issue each fresh review ticket using the frozen candidate as BASE and omit --owned, --repo and --root. Close after actual judgment. Release QA gets only its blind projection and isolated original inputs. Record the independent survey before exposing the mapping. No reviewer can act as a writer. If a review fails, use the failed-work path below.
6. Run dispatch.py rows SCOPE CID to derive assignment objects for the packet or report. Select only the intended current returns. Source defaults to the verdict record ID. Replace placeholder rows, confirm the correct Sources and Evidence links and enter the actual status. Returned rows start BLOCKED. Draft IDs alone do not authorize work. Inspect returns, leases, attempts and decisions with dispatch.py inspect. A scope with outstanding reservations holds.
7. Before replacement run proof.py archive SCOPE. Preserve candidate manifests, guides, logs and messages privately. Retain each full digest-named report and its retained.txt entry. A previous decision never authorizes new work.

```sh
python -B tools/codex_workflow/dispatch.py ticket S-01 implementer rev-42 box-2 --actor writer-17 --repo project --root .workflow-inputs/base --owned app/view.py
python -B tools/codex_workflow/dispatch.py close ID CID verdict-17 writer-17 rev-42 project box-2 app/view.py
python -B tools/codex_workflow/dispatch.py ticket S-01 qa CID qa-box --actor qa-18
python -B tools/codex_workflow/dispatch.py close REVIEW_ID CID verdict-18 qa-18 CID - qa-box -
```

The examples omit intervening work, freeze and automation. Use check.py plan, status,
freeze, candidate, draft or packet, check, guide and ready as described in the manual.

## Recovery transitions

- Register every defect immediately with proof.py issue SCOPE ISSUE SEVERITY. Retain OPEN with dashes and archive earlier evidence. If a stopped worker failed, use dispatch.py fail ID ISSUE RECORD. Triage with dispatch.py triage SCOPE ISSUE AC CAUSE ORIGINAL_ID. Use the exact original assignment, or the imported alias for a mapped legacy issue. Confirm the stable cause and severity independently.
- Dispatch a new authorized writer with --action REPAIR --issue ISSUE. The next attempts are SPECIALIST and REDESIGN. Confirm the specialist diagnosis and redesigned approach first. Each issue attempt is spent at dispatch. An explicit implementer REDESIGN requests high even on LOW. Use a new ticket for a new file list. Record failed attempts and preserve the last known state. No fourth autonomous repair is available.
- For a justified no-edit disposition use --action NO_CHANGE --issue ISSUE --reason "verified explanation of at least sixteen characters" with no writable paths. Attach the actual independent evidence. For an integrated code fix use --action LINK and start the reason with the exact resolved slice issue ID followed by the explanation. Tie it to the same AC and measured slice change after the release issue. Register the release confirmation ticket before the renewed automation. Close it after the fresh survey. Obtain a later, distinct independent retest verdict. No-change must never substitute for a needed repair.
- For a lost thread use dispatch.py interrupt ID WAIT RECORD, then STOPPED with a separate stop receipt after inspecting partial changes and shutdown. To resume, issue ticket with the next suffix via --attempt FULL_ID and --action RESUME. To replace once use REPLACE and a different thread. Keep the same base export, lease, role, ownership, issue and ACs. On another stop record BLOCKED then UNBLOCK with separate changed-condition evidence before RESUME. This does not consume a product repair. A new verification attempt on completed work can use RETEST with the next suffix. Only the latest closing attempt enters the active report.
- Retain each prior issue on later reports. Reconfirm the disposition and fresh independent test on each relevant version. Use separate assignment receipts per remedy. A slice test_engineer or independent reviewer can attest the retest. A release uses distinct independent reviewers. A missing or ambiguous mapping holds. Escalate when independent evidence or an authorized recovery path is unavailable.
- The journal uses numbered create-only transactions and a HEAD pointer. Preserve both. Use [interrupted journal recovery](#interrupted-journal-recovery) after a crash. Never edit its files directly or import records from fixtures.

## Interrupted journal recovery

Stop all writers. Preserve the complete tree, including untracked records and private
backups. Compare the numbered transactions and HEAD with a verified independent
copy. Work in a separate staging copy. If exactly one complete, verified next transaction
exists beyond HEAD, run `python -B tools/codex_workflow/dispatch.py resume-journal`
once there, then `python -B tools/codex_workflow/dispatch.py inspect`. Compare the
result with the actual work. This can advance one valid tip. It cannot recover missing
files. Keep unresolved scopes on hold and reconcile gaps or conflicts with the owner
using a verified backup. Never reset the journal or overwrite newer work.

For a published archive missing its retained entry, preserve the original and archive
the identical report again. If an event was appended before `remember`, confirm the
real message and previous saved events with `inspect` before recording the missing
event. Check actual worker status and partial edits before restarting anything.

## Run and seal

Freeze the tested product and save the manifest as in [the manual](README.md).
Run candidate and draft. Use one assignment verdict per actor. Run automation before
independent reviews. Place detail in the referenced, sanitized evidence record.
For a successful test observation use `8 passed`, `8 of 8 passed` or `8 passed, 0 skipped`.
A comma list may also report zero failed, errors, xfailed or xpassed. Counts must
agree. Use `VERIFIED` only for positively confirmed non-test observations. Use PENDING
outcome for a pending-only CI source with an actual queue reference. Never replace
a conflicting result with positive wording. Record failures as failures and hold.
Put shared command references in Method. Distinct writer and reviewer verdicts need
distinct actor aliases, source IDs and immutable record IDs.

For a trusted unittest project, run this optional adapter **in the isolated product copy**.
It executes test code. Keep stdout JSON, stderr log and the actual process exit together.

```sh
python -B /path/to/tools/codex_workflow/unittest_receipt.py --record log-108 --start tests
```

If test code writes to stdout, retain it and separate the final JSON safely. Reject
partial or ambiguous output. For other runners translate a verifiable machine export,
including all counts and a unique ID per target. Keep the raw result. A required set
has positive discovery, all executed and passed, zero exit, failures, errors, skips,
xfail and xpass. Test expectations outside that set need prior documented authorization.

For release, before revealing the plan or other verdicts, use `proof.py survey` in the
tools directory or invoke the full script path. It prints a blank source-bound record.
Fill actor, candidate, actual UTC, isolated true only when established, and items such as
`{"quote":"retain stock","outcome":"Stock survives restart","disposition":"REQUIRED"}`. Include exclusions, context
and unmapped obligations. Seal the independent response immediately. Preserve its original
order and channel evidence. A receipt is an assertion. It cannot establish isolation.

```sh
python -B tools/codex_workflow/proof.py seal < survey.json
python -B tools/codex_workflow/proof.py template < filled-report.md
python -B tools/codex_workflow/proof.py seal < completed-proof.json
```

The first line applies only to release. The second prints a proof skeleton from the working
Markdown. For JSON-only collection use the same fields directly. The last command stores
canonical JSON in docs/proofs and prints its digest. Sealing alone never validates or clears
a gate. Put that digest in the report's Proof field or the JSON packet. Keep artifacts.

| Proof field | Source and required value |
| --- | --- |
| scope, candidate, environment | Exact scope, full v64- ID and actual environment pin in the manifest |
| plan, chain | Generated from the exact Plan and Chain of the current report |
| jobs | For every CI check store provider (including tenant or project namespace), run, integer attempt starting at 1, target equal to the job check ID, and record matching Sources.Record. Use stable provider IDs and distinct job records. |
| runs | Object keyed by tests and each comp.ID.tests. Each value has id, record, target, command, started and finished UTC and integer exit, discovered, executed, passed, failed, errors, skipped, xfail, xpass. Use the adapter shape. Match record to Sources.Record |
| starts | One actual UTC start per CI check ID, including running jobs. No entry without a known start. Keep waiting when only queued |
| verdicts | Assignment ID including attempt to [actor, immutable verdict record ID]. Use separate verdicts even with shared raw logs |
| closures | Each issue ID to [fix verdict record ID, independent retest verdict record ID]. Both must match assignment sources referenced in Findings |
| after | Dash on first verification. For same-candidate retest use the skeleton's digest of the last invalidating event |
| survey, mapping | Slice uses a dash and an empty object. Release uses the sealed survey digest and zero-based string indices to B IDs, for example `{"0":"B-01","1":"B-02"}`. Use CONTEXT for separately justified context. Leave unmatched items visible with UNMATCHED and hold |

Reconcile each independent item to one B and vice versa. Match the entire mapped quote. Use REQUIRED for included items, EXCLUDED for directly authorized exclusions and CONTEXT for justified context. Flag unresolved items UNMATCHED and hold. Split missing compound items and rerun affected checks. Keep the survey
distinct from the mapped Inventory table. Compare the actual delivered product directly
against the original and all changes. A fully quoted sentence may still hide a missing feature.

## CI and decisions

Blocking and final jobs must start after prerequisite clearance. By default each release
job depends on every slice CI job. To narrow only real dependencies, add a reviewed plan
section. Use full `scope:ci.job` pairs separated by commas. Dash explicitly declares an
independent final job. Unlisted jobs retain all dependencies.

```markdown
## CI order

| Job | Needs |
| --- | --- |
| ci.package | S-00:ci.build,S-01:ci.preview |
| ci.docs | - |
```

An independent job may overlap nonblocking slice CI on the same eventual release inputs.
Retain its actual start, finish and immutable receipts. Wait for every required slice result
before final collection and complete release after all jobs. A changed slice CI result
invalidates the final chain. Keep distinct CI-only sources for asynchronous updates.

Use exact UTC seconds. Wait for distinct verifiable ordering between dependent events.
A test or CI start must follow prerequisite clearance, feedback and the applicable fix.
A release survey must follow required local tests and all required CI. The final verdicts
follow the survey. For slice issues the independent retest verdict follows the fix and run.
A clock tie across these boundaries holds. When clocks disagree or a log is uncertain,
reconcile trusted sources and repeat the affected work. Never adjust timestamps to pass.

Run check on the atomically installed report. A zero status listing alone proves nothing.
Apply [human testing](../../docs/workflow/human-testing.md). Keep all same-candidate events.
After appending each request, reply or invalidation to the report, run dispatch.py remember SCOPE immediately and check again. After a rejection, changes or RECHECK_REQUIRED, archive the invalidated report **before**
replacing evidence. Run fresh tests and reviews with new run IDs, logs, attempts, reviewer
threads and verdicts. Set a later Completed and bind after to the event. An approval never
transfers. For a new candidate archive reconciled history and start with no human rows.
Record any old adverse finding in the retained log and repeat human testing. For issue
closure use a writer's fix and a different tester or reviewer. At release use a reviewer
who confirms the linked slice fix and another who independently retests it. Keep every
known issue visible and reconfirm it on subsequent candidates. Finish with check, guide,
ready and a new direct human reply when required.
