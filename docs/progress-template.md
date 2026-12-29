# Release progress

RecoveryLog = docs/recovery.md
RetainedLog = docs/retained.txt

Record scope authority, LOCAL or RELEASE, brief and plan revisions, baseline, local changes,
candidate identification method, unresolved decisions and next eligible work. Link docs/plan.md.
Keep approved changes separate from the original brief.

Record Architecture, PlatformEngineer, owners and links to catalog, registry,
environments and compatibility records. In each applicable report link its current manifest
and archived versions. Track outstanding per-app approvals and per-repository CI separately.

If ECC was restricted for this run, preserve the restriction on resume. Reconfirm
the stack and policy before a new assignment. Previous skill use grants no permission.

## Work

| Slice | Risk | Owners and active paths | Local status | Candidate | CI | Report | Next action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |

Use TODO, ACTIVE, PASS, FAIL, BLOCKED or RECHECK. PASS requires local evidence for every
assigned AC and required check, including the risk-based reviews. CI is separate. Record N/A,
PENDING, PASS, FAIL or BLOCKED. Honor ci-block on dependencies. Record actual CI job links.
Mark affected work and dependents RECHECK after changes. Never rely on this index alone.

## Human testing

Record HumanTesting mode and approved tester or role. Maintain this index separately from
local PASS and CI. The scope report and actual human response are authoritative.

| Scope | Candidate | Gate reason | State | Guide | Decision source | Blocked dependents | Next step |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |

Use AI_VERIFIED, AWAITING_HUMAN_TEST, HUMAN_APPROVED, CHANGES_REQUESTED, HUMAN_REJECTED
or RECHECK_REQUIRED. Record open previews and how to restart them. Reconcile the exact
version and direct approval source on resume. Preserve independent work and previous events.

## Impact on existing work

Link impact notes from the relevant reports. List changed dependencies, confirmed
retests and unresolved questions. On resume check freshness separately from product
identity. Rebuilding the optional graph does not by itself invalidate any approvals.

## Failures and recovery

| Issue and IDs | Failure count | Last candidate | Cause and evidence | Approach tried | Owner | Next action or unblock condition |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

Use dispatch.py inspect for current actions and budgets. Preserve docs/recovery.md as frozen legacy input. This table is only an index. Carry counts across chats. Preserve unresolved failures. Record the original ticket, numbered attempts, proof IDs, actual thread, stop and replacement receipts, resource locks and any changed condition. At interruption record the active
paths, last check, pending reviews, unresolved decisions and next eligible action.
On resume reconcile the tree, active writers, scope, tests and reports before continuing.

## Handoff

Link docs/reports/release.md for final evidence and original brief coverage. Record local
outcome, CI state, delivery mode, final decision, remaining risks and exact next steps.
