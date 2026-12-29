# Fulfillment demonstration

Mode = RELEASE
Testers = tester1@chat
HumanTesting = RISK_BASED
Architecture = DISTRIBUTED
PlatformEngineer = AUTO

## Slices

| Slice | Depends | Risk | Flags | Checks | CI |
| --- | --- | --- | --- | --- | --- |
| S-00 | - | NORMAL | setup,platform,ci-block | stack.ready | system.bootstrap |
| S-01 | S-00 | HIGH | journey,boundary,business | orders.confirm | system.contracts |
| S-02 | S-01 | NORMAL | complex | worker.restart | system.outage |

## Targets

| Slice | Components | UI | Contracts |
| --- | --- | --- | --- |
| S-00 | orders,worker | - | - |
| S-01 | orders,worker | - | confirmed |
| S-02 | orders,worker | - | confirmed |

## Coverage

| Item | Source | REQ | AC | Slice |
| --- | --- | --- | --- | --- |
| B-01 | Start a local order API and fulfillment worker | REQ-01 | AC-01 | S-00 |
| B-02 | Ship exactly once for each confirmed order, even on duplicate event delivery | REQ-02 | AC-02 | S-01 |
| B-03 | Keep the previous event format readable | REQ-03 | AC-03 | S-01 |
| B-04 | worker restart | REQ-04 | AC-04 | S-02 |
| B-05 | Both repositories require CI and the integrated run must pass | REQ-05 | AC-05 | S-02 |

## Release

| Checks | CI |
| --- | --- |
| mixed.versions | system.integrated |

## Inapplicable

| Check | Basis |
| --- | --- |

## Verification outline

Bootstrap runs in the integration workspace. Bind orders.build and worker.build to the
corresponding repository runs. Replay v1 and v2 events in both delivery orders. Interrupt
the worker after committing a shipment but before acknowledgement and verify a single
shipment after restart. Inspect the correlation ID. Replace example aliases with real job
and command mappings before use. Obtain CI evidence only through authorized channels.

## Test targets

| Check | Command |
| --- | --- |
| tests | fixture procedure |
| comp.orders.tests | fixture procedure |
| comp.worker.tests | fixture procedure |

Pin the exact runner command for tests and each comp.ID.tests before dispatch. Replace sample values. Bind shared commands to distinct target results.
