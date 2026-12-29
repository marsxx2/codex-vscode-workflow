# Reproducible local environments

Owner — architect or assigned platform_engineer. Record tested procedures for a clean
copy. Use the existing stack and the smallest setup that satisfies the project.

| Component | Runtime | Install and start | Readiness | Local endpoint | Isolated data | Stop and reset |
| --- | --- | --- | --- | --- | --- | --- |

## Startup and isolation

Document tool versions, working directories, safe example variables, synthetic accounts,
fixture initialization, ports, data stores, namespaces, queues, caches and dependency
order. Provide a tested startup command or short sequence. Wait for service readiness
with a timeout, capture diagnostics on failure and verify a sample transaction. Use
independent instances for active work, tests and frozen human previews. Keep examples
local and avoid production credentials. Limit reset to disposable synthetic fixtures.

## Failure, recovery and evidence

Document approved substitutes and their limits. Record how to simulate unavailable
dependencies locally, observe a request across components, confirm bounded recovery and
reconcile final state. Include shutdown, restart, migration rehearsal and rollback steps.
Map each platform check to its owner, command, expected result and CI equivalent.
Record an immutable environment configuration ID in each candidate manifest. Store actual
results in reports so normal testing does not rewrite the approved environment definition.
