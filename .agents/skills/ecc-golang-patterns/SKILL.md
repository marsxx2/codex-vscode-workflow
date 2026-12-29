---
name: ecc-golang-patterns
description: "For implementation or repair in an approved Go package. Skip cross-language planning and non-Go components."
metadata:
  source: "https://github.com/affaan-m/ECC/tree/main/skills/golang-patterns"
  variant: "v6-local"
---

# Go implementation

Use only for implementer under the coordinator's assignment and ECC policy.
Stay within existing permissions, file ownership, checks and human decisions.
Use local synthetic data. Skip out-of-scope steps. Never delegate or approve.

1. Check the module, Go version, package contract and local conventions.
   Keep useful zero values. Prefer a narrow interface at its consumer when
   substitution is needed. Avoid introducing abstractions just for tests.
2. Return errors to the caller with operation context and preserve wrapped causes
   with %w when part of the API. Use errors.Is or errors.As for classification.
   Keep private values out of messages. Check errors from writes and finalization.
3. Propagate the caller's context to blocking operations. Bound fan-out and give
   every worker an exit condition. For channel pipelines, identify the closing
   owner and make blocked sends cancellable. Release resources on every path.
   Do not assume a buffered channel cancels in-flight work.
4. When a consumer stops early, verify the producer can exit, workers finish
   and no partial output is published as success. Include ordinary success and
   deadline expiry. Send independent regression needs to the test owner.
5. Use the repository's scoped format, build and test commands within ownership.
   Use race detection only where supported and relevant. Avoid unplanned module,
   toolchain and lockfile changes. Leave shared files with their assigned writer.

Report the affected package, error and cancellation behavior, commands, results
and any unverified cleanup paths. Preserve required independent reviews.
