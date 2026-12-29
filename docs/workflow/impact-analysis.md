# Determine what a change affects

Run this procedure for changes to shared behavior, before dividing implementation work,
after integration or repairs, before human retests and during final verification. A local
edit with known callers can use one short note in the slice report. Use the
[impact template](../impact-template.md) for cross-slice changes or material uncertainty.

## 1. Establish scope before editing

Read the actual baseline, working changes including untracked inputs, accepted behavior,
contracts, test plan and dependency order. Identify changed symbols, public interfaces,
schemas, state transitions, permissions and user-facing outcomes. Before deleting or
renaming a symbol, capture callers under its old name. Query the old graph only if it
matches that baseline. Preserve a short list of locations for the integrated review.

If a [fresh local graph](graphify.md) is available, use impact or affected on the most
important names. Trace a specific path when a boundary is unclear. Distinguish explicit
calls from inferred edges. Inspect the referenced source and actual contracts. Fall back
to editor references, direct searches, imports, routes, test discovery and the diff for
ambiguous, stale, incomplete or missing results.

For multi-component plans use the catalog and registry in [architecture](architecture.md).
Run `python -B tools/codex_workflow/check.py impact api` with the actual component ID.
Compare declared consumers against all authorized repositories, retained messages, generated
clients, supported deployed versions and configuration. Inspect upstream contracts as well.
A static graph covers only its own indexed checkout. Keep external validation gaps visible.

## 2. Verify the relationships

Check dynamic dispatch, configuration, queues, API consumers, data migrations, generated
bindings, external callers, authorization and UI state that static edges may miss. A missing
edge cannot establish safety. Map confirmed effects to files, owning slices, B/REQ/AC IDs,
tests and previously accepted journeys. If shared writes overlap, serialize them. Keep
one owner per shared file and no more than three open subagents.

After integration, refresh once only for useful shared lookups on a stable authorized tree.
Check new callers and compare the old list for removals. Review circular imports after
module changes and at the final handoff. Investigate new cycles and separate preexisting
ones. A graph finding requires confirmation before it becomes a defect or expands scope.

## 3. Decide which evidence to revisit

| Observed effect | Required response |
| --- | --- |
| Confirmed material change to an approved journey | Reopen the affected work, record RECHECK_REQUIRED, rerun checks and obtain fresh human acceptance |
| Indirect dependency or uncertain behavior | Inspect the path, run targeted regression tests and retain a hold when a required outcome remains uncertain |
| Unchanged frozen candidate with verified isolation | Preserve its existing decision, identify the supporting evidence and still run mandated final checks |
| Cache refresh only | Keep the same candidate identity and existing decisions |
| Graph unavailable | Record fallback where relevant, perform direct analysis and continue the normal workflow |

A different tested candidate always needs its own required approval. A changed ancestor verification propagates through Chain even if the direct product ID is unchanged. Any plan or shared definition edit still requires reconciliation across scopes. Follow [human testing](human-testing.md) and
[verification](verify.md) for the actual decision. Never edit an approval, waive a check,
reduce risk, skip the final suite or mark evidence PASS on the strength of the graph.

Record findings in the authorized report or link docs/reports/<scope>-impact.md. Keep
only concise evidence references. During verification alone report in chat without edits.
