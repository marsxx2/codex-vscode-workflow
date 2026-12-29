# Supported versions and recovery

The architect maintains this policy. Put actual test runs in the corresponding report.
Use one row for each supported consumer and producer combination, including released
mobile clients, rolling upgrades and any previous version that may return during rollback.

| Contract | Provider version | Consumer and version | Expected outcome | Test or fixture | Removal condition |
| --- | --- | --- | --- | --- | --- |

Record expected rejections separately. Cover added, removed and unknown fields, validation,
permissions and changed defaults. Specify the migration order, coexistence window, recovery
point, rollback limit and data reconciliation procedure. For events include stored payloads
and duplicates. For a first release without older versions, record that baseline and test
the current pair, invalid versions and supported recovery. Explain applicability for modules.
Link the exact local check or CI job for each obligation. Keep future versions separate.
