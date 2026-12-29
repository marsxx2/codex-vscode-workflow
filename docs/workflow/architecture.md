# Choose and record the architecture

The coordinator selects the smallest mode that fits the brief, actual repository layout
and release model. Record the decision in docs/plan.md. Keep delivery mode (LOCAL or
RELEASE), human testing and platform staffing separate. Use a single coordinating plan
for the authorized product. A slice is a runnable outcome and can span many components.

| Architecture | Choose it when | Additional work |
| --- | --- | --- |
| SINGLE_APP | One application uses a single verification boundary | No catalog. One local project manifest per scope |
| MULTI_APP | Several applications share a backend or libraries | Catalog, UI checkpoints and consumer tests |
| MODULAR_MONOLITH | One deployable has separately owned modules | Record imports, shared transactions and module contract tests |
| MICROSERVICES | Services have independent runtime or version boundaries | Service ownership, mixed versions, recovery and observability |
| DISTRIBUTED | Independent release lines span repositories or require coordinated version sets | Service checks plus repository and revision reconciliation |

Use MULTI_APP for a backend and separately tested clients even if the team ships together.
When profiles overlap choose the service or distributed profile and still follow the
[multiple frontend guide](multi-app.md) for every ui component. Repository aliases work
in any multi-component mode. Use [platform routing](platform.md) independently.

## From design to a valid plan

1. Identify the authorized product, source roots, local edits, owners, existing CI and
   lifecycle of each application. Keep repository-specific rules in effect. Record exact
   writable paths and read-only or external dependencies. Do not expand access by inference.
2. The architect completes [components](../components.md), [dependencies](../dependencies.md),
   [compatibility](../compatibility.md) and the [contract specifications](../contracts/README.md).
   The architect or assigned platform engineer fills [environments](../environments.md).
   Keep these records stable while testing. Store changing results in reports.
3. Extend the [delivery plan](../plan-template.md) with the table below for any mode
   other than SINGLE_APP. Replace the example rows and retain the original four plan tables.
   Every slice has one target row. Use a dash for an empty UI or Contracts cell.

## Targets

| Slice | Components | UI | Contracts |
| --- | --- | --- | --- |
| S-00 | api | - | - |
| S-01 | api,web | web | catalog |
| S-02 | api,admin | admin | catalog |
| S-03 | api,web,admin | web,admin | catalog |

## Scope rules

- Components lists every product part being tested in the slice, including providers and
  consumers needed at runtime. This does not grant permission to edit those parts.
  Assign a writer and paths separately. Cover every catalog component across the plan.
- UI lists targeted frontends whose screens are exercised or changed. Include the ui flag
  exactly when this cell is populated. Plan the first real interface of each app. An API
  schema change alone does not mean ui. Test every in-scope UI at least once.
- Contracts lists registry IDs exercised by this slice. Target the provider and at least
  one declared consumer per listed ID. Cover every declared provider-consumer pair across
  the plan. When the contract itself changes, flag boundary, use HIGH risk and include all
  its consumers. Separate unrelated links if necessary. Test released external clients via
  explicit additional checks. Map any undeclared dependency before continuing.
- For a modular monolith use module components and module contracts. Define allowed imports,
  consistency rules and tests against the actual shared process. Avoid creating services
  solely to fit the workflow.
- Components use local check and CI suffixes in the catalog. Jobs added directly to a
  multi-component Slices or Release row use component.job or system.job. Map each alias
  to an actual named CI job and repository. Keep CI empty in LOCAL. Use unique extra check
  IDs so unrelated commands never share an evidence row.
- Validate with the [checker](../../tools/codex_workflow/README.md). If unavailable, continue independent work and hold affected gates. Check contract and environment files against the actual
  product. Empty templates, a plausible ID or a passing structural check cannot prove coverage.

## Freeze each multi-component scope

After writers stop, use an immutable copy of the exact sources, untracked product files,
dependencies, contract inputs, setup and tests. Record every relevant repository, component,
configuration and contract revision. The integrated release includes all of them. Keep
reports, candidate records, execution output, previews and graph caches outside the snapshot.
Include a reproducible record for working-tree changes. Use immutable content IDs for dirty
trees. Do not use a moving branch, a mutable tag or a bare clean revision for modified files.

Use the [checker commands](../../tools/codex_workflow/README.md) for all profiles.
Run manifest to inspect expected aliases, freeze on approved local exports, then
candidate. Store one JSON file per scope under docs/candidates/. Recompute on resume
and decision. Check all actual repositories and CI pins independently. Keep definitions,
caller maps and historical decisions intact. Repeat affected reviews after changes.
The final integrated candidate requires its own complete verification and human reply.

## Check a change

Use `python -B tools/codex_workflow/check.py impact api` to trace declared consumers,
then verify source, configuration, old clients, queues and actual tests. Include external
callers manually. The command follows downstream edges and lists slices for review. A
cycle is valid in runtime communication only when intentionally designed. Slice delivery
dependencies must remain acyclic. Check upstream dependencies separately when relevant.
