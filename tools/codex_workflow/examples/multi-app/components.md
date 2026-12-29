# Catalog inventory

## Repositories

| Repo | Location |
| --- | --- |
| suite | . |

## Components

| Component | Kind | Repo | Path | Owner | Checks | CI |
| --- | --- | --- | --- | --- | --- | --- |
| api | api | suite | apps/api | inventory | build,lint | - |
| web | ui | suite | apps/web | storefront | build,lint | - |
| admin | ui | suite | apps/admin | operations | build,lint | - |
| mobile | ui | suite | apps/mobile | mobile-team | build | - |

The inventory team owns the database. Frontends read and update it exclusively through the API.
