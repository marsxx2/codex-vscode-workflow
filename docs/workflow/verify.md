# Verification and handoff

Coordinator only. Use this policy for an integrated slice, a repaired candidate or the final
product. For verification alone use isolated disposable copies and return findings in chat.
Do not edit the project, initiate repairs or save reports in that mode.

## Risk and required work

Classify by the highest applicable risk before implementation and recheck the actual diff.
Uncertainty raises the level. Retain existing project, brief, threat-model and plan requirements.

| Scope | Trigger | Required independent agents | Additional work |
| --- | --- | --- | --- |
| LOW | Isolated copy, style or narrowly bounded change without new behavior | code_reviewer | Add qa for user-visible behavior, security for sensitive changes |
| NORMAL | Ordinary feature or integration with known boundaries | code_reviewer and qa | Add security on a security trigger |
| HIGH | Auth, permissions, private data, payments, destructive operations, migrations, boundary changes or broad impact | code_reviewer, qa and security | Clean startup and full regression |
| Final product | All LOCAL and RELEASE handoffs | code_reviewer, qa and security | Clean copy, full suite, original brief audit and all applicable scans |

- Always check the assigned ACs plus build, format, lint, types, tests, controls and review.
  Controls include applicable security checks regardless of reviewer selection. Run every
  required command and confirm actual test discovery. Document genuine technical non-applicability
  in the plan before work. No agent may waive a required check or use N/A for a missing tool.
- Use the auth, private, payment, migration, destructive, boundary and broad flags for HIGH triggers.
- Flag ui for any user interface change. Require qa, visual and accessibility. Flag qa for an
  additional runtime review. Flag setup for clean-start. S-00 always needs clean-start.
- Flag security for new dependencies, input processing, externally exposed configuration,
  sensitive logic, threat-model changes or a prior security finding. Require security,
  secrets, dependency-audit and static-analysis. HIGH and final always include these.
- Extra planned checks and jobs are additive. Flag complex for high implementer effort.
  Require regression for HIGH. Final also requires cross-feature, overview and resolutions
  plus all applicable slice checks, jobs and criteria. Use review for code_reviewer evidence.
- If a finding demands a reviewer, add the trigger and retain that reviewer through retest.
  For a low-risk fix repeat its required reviews. Never reduce risk to avoid a failed check.

## Component and platform checks

Keep all base checks. For platform work follow [platform](platform.md). For component
plans follow [architecture](architecture.md) and record the exact manifest before review.
Use [multiple frontend](multi-app.md) and [service](microservices.md) guidance as applicable.
Map each generated evidence ID to its command, criterion, exact versions and observed result.

| Layer | Required evidence |
| --- | --- |
| Component | Tests and catalog checks per target. Per UI also visual, accessibility and end-to-end checks |
| Contract | Version compatibility for each exercised producer and consumer pair. Events include replay and idempotency |
| Integration | Actual interaction for each listed pair, startup and recovery plus platform checks where assigned |
| System | All prior layers on the full candidate, integrated startup, compatibility and cross-app journeys. For services include outages, observability and rollback |

A shared command can supply several rows if the output distinguishes each result.
Every reviewer still returns a separate verdict ID and record. Use new thread aliases
for each independent review and check them against actual authors, including design.
For MICROSERVICES and DISTRIBUTED record per-service recovery, observability and rollback
for api, service and worker components. For every first UI under RISK_BASED require an
application-specific demonstration. Retain all original final reviews and acceptance.

## Freeze and verify

1. Stop writers. Record baseline and one candidate ID that includes actual code, tests, setup,
   documentation, dependencies and new files. Use a clean revision or a reproducible content
   manifest including local changes. Keep candidate records, reports, progress and runtime outputs
   separate from tested inputs. Always exclude .codex-graph/ and graphify-out/ from the
   manifest, clean test copy and product package. Keep actual project files and tests even
   if excluded from indexing. Never use an index fingerprint as a candidate ID. Record the
   environment and inspect unexpected changes.
2. Run applicable automated checks first. On failure capture evidence and use the repair loop
   before spending time on remaining reviews. Assign each command once for identical inputs,
   environment, scope and phase. Keep logs short, include counts, skips and evidence links.
   Rerun after any relevant change, uncertainty or flakiness. A release always runs afresh.
3. Spawn fresh required reviewers against the same frozen candidate. Assign independent work,
   isolate mutable resources and wait for all. Review the integrated diff, negative cases,
   controls, earlier defects and regression results. Missing required roles block completion.
   Any change to tested inputs invalidates this candidate. Repeat the applicable checks and
   required reviews on the corrected version. Follow docs/workflow/build.md for repairs.

For a focused security review or Playwright journey, [route ECC](ecc.md) to the
existing reviewer. QA must inventory the original release brief before consulting
any skill or prior findings. Never use a skill as review evidence or run the same
command twice for a single phase and unchanged inputs without a retest reason.

## Cross-slice effects

Apply docs/workflow/impact-analysis.md. Check previous callers, tests and changed paths
before selecting extra regressions or a human retest. Add confirmed checks to the plan
without removing existing ones. During final verification the coordinator refreshes once
if useful, enabled and authorized, then reviews cycles and affected shared interfaces. Verification
alone uses fresh reads or direct inspection. Missing Graphify is an optional tool gap.

## Final product and independent audit

Rerun the complete suite. Reproduce setup from the README in a clean disposable copy, with
required untracked files and without secrets, caches or build outputs. Verify installation,
configuration, data initialization, startup, sample output, persistence, recovery, supported
environments, cross-feature journeys and actual integrations. Compare against the development
baseline. Confirm all slice findings and retests. Record authorized substitutes explicitly.

After prerequisite clearance, the local run and all mandatory CI finish, give fresh qa the original overview and approved changes first. Have it independently list
every requested capability, constraint, rule, journey, design target, exclusion and delivery
outcome before comparing to generated requirements. Require observed behavior for runtime
claims. For UI inspect actual browser or platform screenshots for representative states at
agreed desktop and mobile sizes where applicable. Check hierarchy, spacing, fonts, tokens,
components, focus, keyboard, contrast, clipping and overflow against docs/ux.md and references.
Provide sanitized evidence locations. A missing required visual tool or run is BLOCKED.

Use [the record sequence](../../tools/codex_workflow/protocol.md) to seal the initial
inventory separately before revealing generated criteria. Missing isolation holds release.
Reconcile this inventory with the running product, all B, REQ and AC IDs, and evidence.
Complete the release Inventory rows with QA actor, agreed source quotes and per-item sources.
Use full exact excerpts and REQUIRED, EXCLUDED or CONTEXT dispositions. Include missed items even when no generated ID exists. Record PASS, FAIL, BLOCKED or
OUT OF SCOPE per original item. OUT OF SCOPE needs an explicit source of approval. Flag
scope drift, placeholders, unauthorized simulations and unimplemented behavior. Any omission
forces HOLD. For authorized repairs route gaps through the analyst, plan and affected slices,
then repeat full verification. Never edit the brief to fit the implementation.

## Human gate

Follow docs/workflow/human-testing.md. Keep the human event history in each scope report.
For gated scopes, a completed local review only makes the candidate eligible for a human
test after applicable blocking CI. Record a human decision separately. For final acceptance
verify all intermediate gates and the final integrated product, including mandatory CI.

## Evidence and outcome

Use the [checker manual](../../tools/codex_workflow/README.md). Generate the exact
report with draft, preserve previous history, and collect actual source IDs, counts,
assignment results, CI timestamps and findings. Resolve each conflict with a named
fix and independent retest. Set Completed after mandatory evidence, prerequisite decisions and blocking jobs.
Final clearance follows all slice CI. Default every final job to depend on all slice jobs.
Only explicitly independent jobs may overlap nonblocking CI under the CI order table.
A release report binds final slice job receipts. Recheck changed receipts. Repeat stale verification. Use check for
the scope, then guide and ready where required. Recheck every reference in the real
authorized source. If a required validation cannot run, report the gap and hold that
decision. Do not mark a structurally valid record as proof of product behavior.

Record local PASS only with all required local checks, acceptance and independent reviews.
Track CI separately. Apply these decisions in order.

1. **HOLD** for missing or stale local evidence, unmet scope, failures, missing required tools
   or roles, unresolved blockers, leaked secrets, open high or critical findings, or failed,
   skipped or missing required jobs in a completed CI run. A passing report cannot override this.
2. **CI PENDING** only when all applicable local work passed and required remote evidence
   for this candidate is awaited. Identify jobs, authorized next action and resume condition.
   Prior or different-candidate results cannot clear this gate. Honor ci-block prerequisites.
3. **AWAITING_HUMAN_TEST** after providing the required guide for an eligible verified
   candidate. Keep pending requests visible even alongside other blockers. Record CHANGES_REQUESTED,
   HUMAN_REJECTED or RECHECK_REQUIRED as HOLD until resolved. Ungated slices may proceed
   after AI_VERIFIED when dependencies and applicable CI allow.
4. **ACCEPTED** only for a complete integrated LOCAL or RELEASE product with all applicable
   evidence, verified prerequisite approvals and explicit final HUMAN_APPROVED for this
   exact candidate. Report optional CI accurately. This never authorizes publication or deployment.

Return verified setup and usage instructions, scope covered, evidence, exclusions, known risks
and next actions. Never label a slice result as full product completion.
