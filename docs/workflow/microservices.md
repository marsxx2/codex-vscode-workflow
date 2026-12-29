# Service boundaries and distributed verification

Use this guide for MICROSERVICES and DISTRIBUTED and for any comparable service boundary.
Keep the product scope and authorization in the brief. Run drills in local disposable
environments with synthetic inputs. Preserve all existing CI and acceptance requirements.

## Assign ownership

Record each service, worker, gateway and critical shared package. Name its owning team,
repository, version policy, data stores, private configuration and responsibilities.
Identify the single owner of each schema and migration. Document shared storage exceptions,
cross-service writes and how consistency is maintained. Check callers in both directions,
including jobs, callbacks, queues, subscriptions, released clients and external consumers.

Use one contract ID per supported interface revision. For each affected pair retain real
provider and consumer examples plus negative cases. Specify timeouts, retryable errors,
idempotency keys, delivery semantics, backoff limits and failure outcomes where applicable.
Describe an interrupted multi-step operation, the durable recovery point, reconciliation,
and any required compensation. Define who resolves an unrepairable partial outcome.

## Coordinate repositories

1. Use one authorized coordination root for the plan, catalog, reports and acceptance.
   Inventory workspaces by alias. Respect the instructions of every target root. Verify
   the actual checkout, dirty inputs, branch restrictions and available tools before edits.
   Missing access blocks only affected work. Do not automatically clone or alter other repos.
2. Record per-repository baselines and immutable tested inputs in each scope manifest.
   Include per-service build IDs, schema and event versions, infrastructure fixtures and
   integration environment. Keep each writer inside the assigned repository and paths.
   A generated client in another repository has its own owner.
3. Confirm provider and consumer CI against the individual pinned revisions. Map the
   integrated job to the full candidate. Check whether a green job used a stale dependency
   or excluded an impacted service. Preserve CI PENDING until required evidence arrives.
4. Define compatible rollout and rollback order as a written and locally rehearsed plan.
   A service can have independent version evidence. Final product acceptance applies to
   the exact integrated combination. This workflow does not publish or deploy anything.

## Integration and recovery matrix

| Scenario | Required observations where applicable |
| --- | --- |
| Provider and client version combinations | Current and supported older endpoints, unknown fields, error codes, authorization and expected rejections |
| Dependency timeout or unavailable service | Bounded retry, useful failure, no duplicate effect, recovery and eventual consistency within the agreed limit |
| Event replay or worker restart | Duplicate, delayed, invalid and out-of-order fixtures, acknowledgement timing, poison message isolation and one intended business effect |
| Partial transaction | Durable state after interruption, compensation or restart, reconciliation and no unauthorized cross-store mutation |
| Schema evolution | Read old data, compatibility during transition, forward repair and limits on rollback |
| Observability | Trace a synthetic request or event through logs, metrics or spans, identify the failed hop and confirm redaction |
| Recovery rehearsal | Start an isolated copy of the supported prior version against compatible fixtures and verify preserved state |

For a first release without a prior build, document the baseline and demonstrate clean
recovery from a failed attempt. For a version combination outside the supported window,
verify safe rejection. Record owner, test command, precise versions and evidence per row.
Add extra slice checks for applicable risks early. Keep all final system checks.

## Example

If a new publisher adds an event field that an old reader rejects, update and verify
the reader first. Rehearse both publisher versions with it. Confirm how retained
messages drain and which rollback order remains safe. Capture evidence before approving
the compatibility window. See the [fulfillment plan](../../tools/codex_workflow/examples/distributed/plan.md).
