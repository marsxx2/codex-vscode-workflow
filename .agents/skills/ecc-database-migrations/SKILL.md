---
name: ecc-database-migrations
description: "For an assigned relational schema change or backfill. Skip ordinary queries, fresh empty schemas and deployment."
metadata:
  source: "https://github.com/affaan-m/ECC/tree/main/skills/database-migrations"
  variant: "v6-local"
---

# Database migrations

Use only for architect or implementer under the coordinator's assignment and ECC policy.
Stay within existing permissions, file ownership, checks and human decisions.
Use local synthetic data. Skip out-of-scope steps. Never delegate or approve.

## Work from a version pair

1. Identify the engine and migration runner versions, schema owner, readers, writers,
   background jobs, constraints and oldest supported client. The architect specifies
   the transition and recovery boundary. Only the assigned implementation writer
   may change migration files. Never rewrite applied history.
2. Identify table rewrites, lock duration, index creation limits and transaction
   boundaries for that engine. Verify assumptions with its installed version.
   Separate schema expansion from data movement. Keep new fields compatible with
   existing writers. Check both empty and populated synthetic fixtures.
3. For a rename, keep the old field authoritative while introducing the new one.
   Move every writer to atomic dual writes. Once older writers and pending work
   have drained, backfill bounded key ranges with independent commits. Record
   progress after each commit. Make retries idempotent and compare values including
   nulls, missing rows and late writes before switching reads.
4. Retain compatibility through the rollback window. Describe any later removal
   as separate work. No destructive changes or live migration. Rehearse the old
   reader on the expanded schema and recovery after interrupting a batch locally.

## Evidence

Report the version pair, lock assumptions, untouched old-client behavior, row
counts, mismatch count, retry result and last reversible step. Give the independent
tester a failure case, such as a write between two batches. Keep HIGH risk and
all original review gates. A design records expectations only.
