# Dependencies and contract registry

Record one directed provider-to-consumers row per in-scope contract. The provider owns
the API, publishes the event or exports the module. Use comma-separated component IDs.
The provider and consumers must exist in the component catalog. Keep distinct IDs for
coexisting revisions. The checker reads each referenced local spec under docs/contracts/.

## Contracts

| Contract | Kind | Provider | Consumers | Version | Spec |
| --- | --- | --- | --- | --- | --- |

Use api, event, rpc, package, module or data. Version is an immutable revision label,
for example v2.1.0. Spec is relative to docs, for example contracts/orders-v2.yaml.
If components are independent, explain the absence of links and verify the claim.

## Runtime and build edges

For each link record route, topic or import, authorization, implementation locations,
generation command, compatibility window, rollout order and failure behavior. Include
runtime configuration, queues, storage, libraries, background jobs and startup ordering.
Distinguish build dependencies from runtime calls and delivery prerequisites. Document
cycles and how startup avoids deadlock. Record data ownership and read/write rules.

## Consumers outside this plan

List released clients, other teams, legacy consumers and unowned endpoints. Name supported
versions, available fixtures or authorized contract results, missing evidence and the
responsible reviewer. Add required checks to the plan for these consumers. An absent edge
in the registry or graph cannot establish that a change is safe.
