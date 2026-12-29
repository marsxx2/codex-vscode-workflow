---
name: ecc-e2e-testing
description: "For Playwright browser scenarios assigned to test_engineer or qa. Skip native-only UIs and other browser runners."
metadata:
  source: "https://github.com/affaan-m/ECC/tree/main/skills/e2e-testing"
  variant: "v6-local"
---

# Playwright journeys

Use only for test_engineer or qa under the coordinator's assignment and ECC policy.
Stay within existing permissions, file ownership, checks and human decisions.
Use local synthetic data. Skip out-of-scope steps. Never delegate or approve.

1. Verify the target process, effective origin, storage and dependent services
   belong to the isolated test environment before any mutation. Use separate
   synthetic accounts and browser contexts. Stop a mutation if isolation is unclear.
2. The test engineer owns assigned tests. QA exercises the frozen build without
   edits and first inventories the original brief independently at release.
   Map one user action to an observable outcome and a failure or denial.
3. Prefer accessible role and label locators scoped to the intended container.
   Use stable test IDs when semantics are insufficient. Register response waits
   before the action. Wait for specific UI state with retrying assertions.
   Avoid sleeps and global network-idle assumptions.
4. Verify persistent changes in a fresh context or through a second supported
   client. Confirm failed actions leave storage and other views unchanged.
   Example — an admin changes stock from 5 to 2. Refresh the storefront and
   confirm 2. A denied customer update must leave it at 2 after another refresh.
5. For instability, reproduce with the same fixture and inspect the first failure.
   Never hide it with skips, quarantine or extra retries. Keep traces and captures
   isolated and redact private data. In verification-only work discard test output.

Report AC, browser, viewport, initial state, action, expected and observed results,
first failure and retest separately. Preserve independent keyboard, visual and
accessibility checks. A response status alone cannot establish a user outcome.
