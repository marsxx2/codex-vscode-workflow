# Build, repair and resume

Coordinator only. Use docs/plan.md and docs/workflow/verify.md. For a whole project,
initialize docs/progress.md once from docs/progress-template.md. Preserve existing work
and reports. Record the baseline before edits. Pass short assignments and paths. Initialize docs/recovery.md and docs/retained.txt once per project under the [checker manual](../../tools/codex_workflow/README.md), including single-slice work. Inspect
failed checks, warnings, skips and uncertainty in full.

For component plans use [architecture](architecture.md) to resolve repository aliases,
targets, supported versions and ownership. Read [multi-app](multi-app.md) for shared
clients and [microservices](microservices.md) for distributed work. Confirm actual write
permissions in each repository before scheduling. Keep each component's CI evidence distinct.

## Pick one eligible outcome

Choose the next approved slice whose dependencies pass local checks, acceptance and
required independent review **and** any required human testing. Read
docs/workflow/human-testing.md. Enforce explicit ci-block prerequisites. A failed mandatory
job reopens the affected work. Keep moving on unrelated approved work.
For a new repo S-00 supplies a runnable entry point, reproducible dependencies, safe example
configuration, local data setup, test harness, README and install, start and check commands.
Generate agreed CI files. Once the harness is ready have test_engineer independently test
installation and actual sample output in a clean copy.

## Map dependencies

On a stable shared change, use docs/workflow/graphify.md only for a concrete dependency question.
The coordinator may run `python tools/codex_workflow/graph.py sync --coordinator` on
stable inputs. Use docs/workflow/impact-analysis.md for callers, tests, and shared ownership.
Capture old symbol references before renames. For a small isolated edit go directly to
source. Lack of a graph never blocks the build.

## Keep handoffs small

Use [the record sequence](../../tools/codex_workflow/protocol.md). Issue a dispatch ticket
with dispatch.py before every attempt. Use dispatch.py close for measured returns. Transfer its ID to the report. Keep a unique original ticket per
assignment, an increasing attempt suffix per execution and the actual thread alias per actor. Retain the original dispatch ID
for recovery and link each replacement thread to it. Prefer a fresh context with
only the needed excerpts. When history carries over, do not assume QA is blind.
Use a separate isolated review context if needed. Before dispatch record the role, thread, authorized
base, candidate if frozen, scope, phase, ACs, contract or plan hash, exact writable
paths and isolated resources. Give the child only applicable excerpts and paths.
Direct it to return that ID, actual touched paths, counts, result, source IDs, blockers
and a one-line reason. Keep raw observations at their source. Reconcile one assignment
row per result against the original ticket, including actual new and modified files.
For the optional packet path use [JSON receipts](../../tools/codex_workflow/receipts.md).
Keep the packet with the coordinator. Send only the single assignment to the child.
A writer reports the authorized base. Bind that contribution to the integrated candidate
after checking the actual diff. Reviewers must return the full candidate ID directly.
For fresh release QA send only the brief, changes and isolated run location until the
independent inventory is complete. Then supply ACs for reconciliation.

If context is tight, checkpoint authority, next eligible slice, current ID, active
writers, open decisions, failures, pending jobs and evidence paths in progress. Start
the next chat from that index, status --brief and the source records. Reuse verified
design and diagnostics only when inputs, purpose, phase, target and environment match.
Never reuse an independent verdict for changed inputs or a new final pass.

## Assign writers

For platform slices apply [platform](platform.md). Reserve a writer slot for the optional
specialist when selected. Keep one owner for environments and shared infrastructure.
Use the following assignment pattern for ordinary application work.

For eligible assignments, use [ECC routing](ecc.md) with the actual component stack.
Choose the main source of risk when two skills fit. On repair or resume recheck the
assignment. No skill changes the number of writers, required checks or repair limits.

1. Confirm contracts, ACs and a file ownership list. Give one implementer the production,
   setup and usage docs and test_engineer the independent tests and fixtures. Where feasible
   show the test failing before a fix. Use medium implementer effort by default. Explicitly
   request high reasoning effort when spawning for HIGH risk, complex work or a redesigned
   repair. If the client cannot honor the override, disclose the actual or unknown effort.
2. For independent work with stable interfaces, assign two instances of implementer,
   e.g. server and client, plus one test_engineer. Keep the three-thread limit. Give each
   instance disjoint paths, expected outputs, checks and an isolated environment.
   One owner handles shared files, manifests, migrations, generated clients and lockfiles
   in a serial step. Serialize conflicting edits and resource use. If an interface changes,
   pause affected work, reconcile with architect, refreeze and update assignments and tests.
3. Wait for all writers, resolve integration conflicts, check the actual tree including
   untracked files and close the threads. Freeze the tested inputs. After each integrated
   slice or repair, sync once only if useful and authorized and identify affected ACs, regression checks
   and existing human decisions. Keep graph output separate. Run the checks and
   independent reviews in docs/workflow/verify.md. Preserve relevant findings even when
   automated checks fail first. Do not start dependent work on a failed slice.

For each multi-component scope prepare the exact manifest and candidate ID before
generating a report. Run component, contract, integration and system checks at the
applicable scope. Report affected versions, consumer regressions and recovery results.
Reconcile stale manifests, new code and plan fingerprints on every resume.

## Repair loop

Register each issue with proof.py issue before editing a report or repairing. Use dispatch.py triage and journaled tickets per the record sequence. Preserve docs/recovery.md unchanged. Preserve scope, AC, issue, cause and original assignment across candidates. Issue explicit REPAIR, SPECIALIST and REDESIGN tickets in order. Register failed attempts with dispatch.py fail. Use dispatch.py interrupt for operational waits.
Wait for the assigned result. A partial reply, timeout or unavailable child holds
the assignment. Record WAIT, inspect the thread and diff, release confirmed idle
resources and record STOPPED with direct evidence. Then use RESUME for the original
or REPLACE once for a new thread. After another interruption use WAIT, STOPPED and
BLOCKED. Require UNBLOCK with a changed condition before further work. No second
replacement. Missing stop evidence keeps WAIT. Never run overlapping replacements. Never accept a substitute reviewer or self-review. Missing tools or technical permissions go to BLOCKED.
Pending human decisions use AWAITING_HUMAN_TEST. They are separate from repair attempts.
Verification-only requests never enter this loop.

| Failure of the same issue | Action |
| --- | --- |
| First | Reproduce, identify the cause, assign implementer a focused repair and test_engineer a regression. |
| Second | Bring in the relevant specialist for root-cause analysis. Test a new hypothesis before changing code. |
| Third | Reassess design with architect or the relevant owner. Try a materially different authorized solution at high effort. |
| Still failing | Mark BLOCKED with the exact evidence and unblock condition. Continue independent work. |

After each repair retest the defect and rerun the applicable checks and reviews on the new
candidate. If a remedy needs a new decision, defer affected work. Carry counts across resumes.
Revisit blockers before handoff. After three attempts stop autonomous repair of that cause. Obtain an owner decision and new evidence. Keep the exhausted record, append UNBLOCK after an explicit changed condition and require an independent retest before RESOLVED. This never grants a fourth autonomous attempt. Preserve the original acceptance criteria.

## Continue or finish

Run proof.py archive SCOPE before replacing a report. Retain prior logs, guides and manifests. After each result update docs/reports/<slice-id>.md and the whole-project progress index.
At AI_VERIFIED, apply the human testing policy. If a gate is required, prepare its guide,
open the request and record the human response in the report. Hold all dependent work until
approval. Continue disjoint work only when the test version can stay isolated. On changes
or rejection follow the feedback routing and repair loop. Reopen affected approvals and
dependents after relevant changes. A single-slice request never expands to other features.

When every slice passes its applicable gates, run full release verification in either mode.
Save docs/reports/release.md. After any release fixes recheck affected slices, repeat full
verification and obtain new final acceptance. Only mark ACCEPTED after an explicit human
decision on the exact tested final candidate. Keep the actual outcome in progress.

If nothing else is eligible, record remaining IDs, evidence, unmet prerequisites and next
action. Report HOLD, CI PENDING or AWAITING_HUMAN_TEST as applicable. Never wait indefinitely for an
external action. On resume compare the actual tree, brief, approvals, plan, reports and
active writers. Preserve work and failures, invalidate stale evidence and continue at the
first eligible step. Resume a pending CI handoff only after matching evidence to the candidate.
