---
name: ecc-python-testing
description: "For pytest work on an approved Python component. Skip unittest-only suites and non-Python testing."
metadata:
  source: "https://github.com/affaan-m/ECC/tree/main/skills/python-testing"
  variant: "v6-local"
---

# Python tests with pytest

Use only for test_engineer under the coordinator's assignment and ECC policy.
Stay within existing permissions, file ownership, checks and human decisions.
Use local synthetic data. Skip out-of-scope steps. Never delegate or approve.

1. Start from the AC and contract. Identify the project's configured interpreter,
   test roots, markers, plugins and async mode. Use its existing test entry point
   and coverage policy. Confirm collection includes the intended node IDs.
2. Isolate writable state per case. Prefer tmp_path, scoped monkeypatch changes,
   reversible fixtures with cleanup and independent database transactions.
   Share immutable expensive setup only when it cannot influence another test.
3. Use pytest.mark.parametrize with readable IDs for boundary pairs, invalid
   inputs, denial and recovery. For a quantity limit N, check N and N+1. Assert
   the committed quantity and lack of a second event after a refused update.
   Derive expected results independently of the function under test.
4. Patch the name where the consumer looks it up. Keep core behavior real and
   mock only approved boundaries. Use precise exception types and verify state
   after failure. For async tests use the installed runner's lifecycle and check
   cleanup of pending work. Keep a real integration case when the plan requires it.
5. In an authorized build show a focused regression failing before the repair
   where feasible. Confirm it fails for the intended reason and rerun on the fix.
   Do not edit production files, introduce a blanket coverage target or weaken tests.

In design provide fixture and scenario mappings. In a build report AC, test IDs,
command, discovered, executed and skipped counts, first failure and final result.
Flag empty collection, unexpected xfail or xpass and missing dependencies.
