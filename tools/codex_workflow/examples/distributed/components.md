# Fulfillment inventory

## Repositories

| Repo | Location |
| --- | --- |
| sales | workspace/orders |
| logistics | workspace/fulfillment |

## Components

| Component | Kind | Repo | Path | Owner | Checks | CI |
| --- | --- | --- | --- | --- | --- | --- |
| orders | api | sales | . | sales-team | build,lint | build |
| worker | worker | logistics | . | shipment-team | build,lint | build |

The API owns order state and its transactional outbox. The worker owns shipment state.
Neither application writes to the other's database.
