# Catalog demonstration

Mode = LOCAL
Testers = tester1@chat
HumanTesting = RISK_BASED
Architecture = MULTI_APP
PlatformEngineer = AUTO

## Slices

| Slice | Depends | Risk | Flags | Checks | CI |
| --- | --- | --- | --- | --- | --- |
| S-00 | - | NORMAL | setup,platform | smoke | - |
| S-01 | S-00 | NORMAL | ui,journey | storefront.list | - |
| S-02 | S-00 | HIGH | ui,auth | admin.denial | - |
| S-03 | S-00 | NORMAL | ui | mobile.refresh | - |
| S-04 | S-01,S-02,S-03 | NORMAL | ui,business | stock.handoff | - |

## Targets

| Slice | Components | UI | Contracts |
| --- | --- | --- | --- |
| S-00 | api | - | - |
| S-01 | api,web | web | catalog |
| S-02 | api,admin | admin | catalog |
| S-03 | api,mobile | mobile | catalog |
| S-04 | api,admin,web,mobile | admin,web,mobile | catalog |

## Coverage

| Item | Source | REQ | AC | Slice |
| --- | --- | --- | --- | --- |
| B-01 | Start a synthetic catalog locally | REQ-01 | AC-01 | S-00 |
| B-02 | The storefront lists available items | REQ-02 | AC-02 | S-01 |
| B-03 | An operator can change stock from the admin interface | REQ-03 | AC-03 | S-02 |
| B-04 | Customers cannot update stock | REQ-04 | AC-04 | S-02 |
| B-05 | The mobile app displays the same stock | REQ-05 | AC-05 | S-03 |
| B-06 | A change must appear in both clients after refresh | REQ-06 | AC-06 | S-04 |
| B-07 | Keep existing catalog-v1 client support | REQ-07 | AC-07 | S-04 |

## Release

| Checks | CI |
| --- | --- |
| catalog.legacy | - |

## Inapplicable

| Check | Basis |
| --- | --- |

## Verification outline

Exercise the frozen API fixture from each consumer. For AC-06 set SKU-A from 5 to 2
in admin, refresh both clients and verify both show 2. A customer write must leave stock
at 2. Keep per-client screenshots and request logs. Use the last supported mobile build
for catalog.legacy. Supply actual command, environment and evidence mappings before use.

## Test targets

| Check | Command |
| --- | --- |
| tests | fixture procedure |
| comp.web.tests | fixture procedure |
| comp.mobile.tests | fixture procedure |
| comp.api.tests | fixture procedure |
| comp.admin.tests | fixture procedure |

Pin the exact runner command for tests and each comp.ID.tests before dispatch. Replace sample values. Bind shared commands to distinct target results.
