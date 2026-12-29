# Optional JSON handoffs

Use the [checker](README.md) from the coordination root. Keep the packet private and
outside product inputs. Both commands print to stdout. Neither runs tests, contacts a
provider, writes a report or adds approvals. Manual drafts remain supported.

1. After freeze and candidate, run `python -B tools/codex_workflow/check.py packet S-01 ID`.
   Save successful output separately. It starts blocked. Do not pass a whole packet
   to a child. Keep release QA's first inventory isolated from the plan and other work.
2. Give each writer a stable dispatch ID, role, scope, authorized base, ACs, exact paths,
   resource leases, expected checks, contract and stop conditions. Record a distinct
   thread ID. Verify touched and untracked files against that ticket. Bind writer results
   to the actual integrated candidate only after inspection. Send each reviewer the
   frozen ID. Use dispatch.py rows SCOPE CID for a blocked projection. Use the job's original ID and actual closing thread after replacement.
3. Ask for the assigned row and supporting observations only. Keep all failures, waits,
   actual model and effort if visible, attempts and raw logs with their source.
   Missing roles, skipped tests, unknown observations and contradictory claims hold work.
4. Populate the packet and run `python -B tools/codex_workflow/check.py collect S-01 ID < packet.json`
   in a shell with input redirection. Feed JSON via stdin on other shells. A malformed
   or failing packet holds. Preserve the rejected packet and actual failures. Re-run
   after correction. Review output before atomically installing it as the active report.
   Run check separately. Successful collection can still mean pending CI or a human gate.

## Fields

Keep the generated Scope, Candidate, Plan and Chain. Set Proof to the digest from
[the record sequence](protocol.md). Copy the original ticket and attempt into ID.
Use the same filled draft to prepare the proof or assemble the JSON envelope directly. Set Completed from actual UTC evidence.
Names and status values are case sensitive. Supply each key once. Counts are JSON integers.

| Field | Required data |
| --- | --- |
| Assignments | One object per assignment with all generated keys. Set Actor, Owned, Changed, Result and Source. Keep the candidate, phase and AC scope accurate. Add separate rows and source IDs for split writers. For a writer with no edits, begin its source Method with `no-change ` followed by the actual verified contribution |
| Checks | Each generated ID maps to an array of result and source ID. Append discovered, executed, failed and skipped for each test run. Append UTC or a dash for each CI job |
| Sources | Map each source ID to an array of method, observed summary, immutable record ID and outcome. Use a unique record per reviewer. A verdict may reference a common run in its method |
| Inventory | At release, one array per obligation with item ID, independent QA actor, exact quote and item evidence source. Include exclusions. Leave empty for a slice |
| Findings | Arrays of issue ID, severity, state, resolution and retest source. Packets carry known issue IDs. Register new issues first. Preserve all rows and provide fresh fix and retest records |

These fragments illustrate one observed run and the structure of a reviewer return.
Replace every value from real evidence. Fragments alone cannot pass collection.

```json
{
  "Checks": {"tests": ["PASS", "run-42", 8, 8, 0, 0]},
  "Sources": {"run-42": ["pytest tests/cart", "8 passed, 0 failed", "log-42", "PASS"]},
  "Assignments": [
    {"ID":"A-S-01-0123456789abcdef0123456789abcdef.1","Role":"code_reviewer","Actor":"thread-29","Phase":"verify",
     "Candidate":"FULL-ID","ACs":"AC-02,AC-03","Owned":"-","Changed":"-",
     "Result":"BLOCKED","Source":"review-29"}
  ]
}
```

Use a runner's structured results after matching the exact command, candidate, phase,
target and environment. Inspect totals against raw discovery. The importer cross-checks the sealed runs, ticket verdicts, positive summaries, issue history and QA inventory. It cannot authenticate a log, author or reply.
