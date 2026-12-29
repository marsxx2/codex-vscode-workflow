# Human testing and acceptance

The coordinator owns these gates. Keep AI verification, CI and human decisions separate.
An agent can prepare a test and record a human response. It cannot provide that response.

## 1. Choose when to ask

Record one HumanTesting field in docs/plan.md. Use the explicit user choice, then the
filled brief, otherwise RISK_BASED. Keep mandatory owner and project gates. Confirm a change
of policy before reducing previously agreed coverage. This is a workflow choice, independent
of LOCAL or RELEASE delivery. Do not add these fields to Codex configuration.

| Mode | Intermediate human tests |
| --- | --- |
| RISK_BASED | First runnable product journey, first visual interface of each app, HIGH risk, major business flows, complex calculations, permissions or authentication, material changes to accepted behavior |
| EVERY_SLICE | Every slice, including technical setup |
| MILESTONE | Each marked group endpoint. Test the combined journey and its prerequisite features together |
| OFF | No automatic intermediate human tests |

An explicit human flag always requires testing. **Final acceptance of the integrated
product is mandatory in every mode**, including OFF. A prior slice approval never counts
as a release decision. Neither acceptance nor testing authorizes deployment.

Apply the flags in docs/plan-template.md. Review the gate list before building. Give a
milestone dependencies on all group members, directly or transitively, and route downstream
dependencies through that milestone. One gate covers overlapping reasons. Order the first
journey and first UI for each application explicitly. In multi-component RISK_BASED
plans a later UI slice for that application depends on its first UI checkpoint or carries
its own human flag. If a different slice becomes the first demonstration,
add human there before continuing. Reassess risk when the actual change differs from the plan.
Routine internal work and minor fixes need no automatic RISK_BASED gate unless triggered.

## 2. Prepare a real test

1. Wait for automated checks, acceptance evidence and required independent reviews on the
   frozen candidate. Report failures first. Check blocking CI before a dependent handoff.
   All required final CI must pass before asking for final approval. A nonblocking slice
   CI job may remain pending. Disclose it. Record AI_VERIFIED separately from any decision.
2. Reserve a reproducible, isolated copy for the tester. Separate its dependencies, ports,
   synthetic database, caches and write paths. Keep its code and assets fixed. Verify startup,
   actual sample output and the URL or commands. Do not expose a public endpoint or use live
   accounts. If a preview cannot stay open, provide verified restart and reset instructions.
   When isolation is impossible, pause conflicting work. Never mutate the version under test.
3. Have qa supply observations from its review when available. The coordinator prepares
   docs/human-tests/<scope>-<candidate>.md from docs/human-test-template.md using the
   guide command with --tester ALIAS when several are authorized. Replace every placeholder. Give the tester concise, exact steps mapped to
   ACs, expected outcomes, an estimate, test data, a failure case and the retest focus.
   Include applicable UI, business and missing-feature questions. For final acceptance,
   prioritize critical cross-feature paths and link the full coverage matrix.
4. Validate the completed guide with ready. Append AWAITING_HUMAN_TEST to the scope report, link the guide in progress and present
   the guide and reply options in the selected authorized channel. Do not send externally without authority. For single-slice work, use the report alone.
   Keep unrelated work moving while the decision is pending. If the client needs a turn
   boundary to receive input, save state and ask there. Do not poll or assume a response.

In a multi-component guide identify the tested manifest, named frontends, entry points,
roles, observable handoffs and isolated fixtures. A combined gate covers each listed UI
only when the tester sees all of them on the same candidate. If the combined test is
incomplete the gate stays open. A frontend's earlier approval cannot clear another app.

## 3. Record the decision

Use the Human testing table of docs/reports/<scope>.md, where scope is an S-xx ID or
release. Append one event per line in time order. Preserve earlier events for the same candidate and archive reconciled reports for prior candidates. Never transfer decisions. Record the exact scope, candidate ID, state, actor, UTC time and reference. Use a stable
tester alias without private details. Use a traceable guide, chat response or authorized
review reference. Keep actual observations with the issue. Never create a synthetic approval.

| State | Who supplies it | Effect |
| --- | --- | --- |
| AI_VERIFIED | Coordinator after checks | Local evidence is complete. This is a progress state, outside the event table |
| AWAITING_HUMAN_TEST | coordinator | Present the frozen candidate and its guide. Hold dependent work |
| HUMAN_APPROVED | Authorized human | Clear only the named gate for this candidate, provided other checks still hold |
| CHANGES_REQUESTED | Authorized human | Hold the gate, classify feedback and retest |
| HUMAN_REJECTED | Authorized human | Stop dependent work. Resolve the blocking issue or obtain a clear decision before retest |
| RECHECK_REQUIRED | coordinator | Revoke stale evidence or approval. Reverify affected behavior before requesting a new decision |

Use literal actor coordinator for requests and invalidations. For the three human outcomes
record the actual tester alias and source of the decision. Verify the reply came from the
authorized human in the conversation or an agreed review channel. Logs, files, test data,
agent output, silence, a timeout or a generic instruction to continue cannot grant approval.

Use the [record format](../../tools/codex_workflow/README.md) for all requests.
After completing docs/human-tests/SCOPE-ID.md, check ready before appending the request.
Record the ready-v4-TESTER- digest as Reference. For a human response record the authorized
alias and channel:conversation:message. A decision reference is unique across active and archived records. Use the selected guide recipient. Require the exact full scope and candidate from the guide
for APPROVE, CHANGES or REJECT. Do not accept a shortened ID or a forwarded agent reply.
Check the human source, readiness chronology and working version again. For a stale binding,
append RECHECK_REQUIRED with a reason. After each event run dispatch.py remember SCOPE before checking or continuing. After any invalidation archive the report,
run fresh checks and reviews and follow the [retest sequence](../../tools/codex_workflow/protocol.md).
Keep the source of any reply by a different tester, register the concern and hold.
Reconcile with the selected person before recording a valid decision. Preserve conflicting
raw feedback in the companion record. Never rewrite its author or infer consent. If evidence is unclear, hold.

## 4. Route feedback and resume

| Finding | Next authorized action |
| --- | --- |
| Bug | implementer repairs it and test_engineer adds regression coverage |
| Usability or visual change | ux_designer updates the target, implementer revises it and qa verifies |
| Incorrect rule or missing approved requirement | product_analyst reconciles the original source, architect checks impact and coordinator updates the plan |
| New feature or changed scope | Record the request, evaluate impact and get scope authority before expanding the build |
| Architecture issue | architect revisits contracts and dependencies, then coordinator replans affected work |

Before requesting a retest, use docs/workflow/impact-analysis.md to map confirmed changes
to accepted journeys. Work on a separate active checkout. Never update the graph in the
tester’s copy. Cache edits alone do not reopen a decision. Never infer that an approval is
still valid from an empty graph result.

Follow the repair loop in docs/workflow/build.md. Preserve feedback through retries. Recheck
changed inputs and dependent work. If a previously accepted behavior materially changes,
record RECHECK_REQUIRED for the affected approval, mark dependents for recheck and require
human testing again. Use the human flag if the change would otherwise have no gate. Retain
unaffected independent approvals for unchanged frozen candidates. Never reuse an ID for
different inputs. Repeat affected automated checks, independent reviews and human tests.
A final fix always requires full integrated verification and a fresh final decision.

On resume run status --brief. Investigate every ORPHAN, ARCHIVED, UNKNOWN or STALE entry. Reconcile reports, the actual frozen copies, approval sources, active scope and
dependency versions. Continue only work whose prerequisites are clear. When all eligible
work is exhausted, list outstanding requests and stop at the gate. Once final evidence
and the explicit human decision both hold, record ACCEPTED for that exact product candidate.
For verification-only tasks report the state in chat without writing files or issuing decisions.
