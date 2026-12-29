# Change impact

Scope and candidate — [slice or release, baseline, tested input ID and contract revision]

Analysis — [fresh Graphify version and snapshot, or direct inspection and reason for fallback]

Change — [interfaces, symbols, storage, permissions and user-visible differences]

For component plans identify affected repository pins, providers, consumers, supported
versions, data owners, generated clients and operational dependencies. Record gaps between
declared dependencies, source and observed traffic in the local synthetic environment.

## Findings

| Changed item | Consumer and source location | Direct, indirect or uncertain | Slice and ACs | Required regression | Human retest and reason |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

## Confirmation

- Identify the actual code, diff or runtime evidence confirming each relationship.
- Record deleted names, missed dynamic paths, external consumers and new or existing cycles.
- List affected owners, shared files to serialize and changes to required checks.
- Link test results, changed approval requests or evidence for preserving unaffected decisions.
- Identify remaining gaps. Keep human decisions only in the appropriate scope report.
