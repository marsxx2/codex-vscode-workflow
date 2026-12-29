# Components and repository inventory

For a multi-component project, the architect fills both tables before planning. Use lowercase
IDs beginning with a letter, followed by letters, digits, hyphens or underscores. Reserve
system for shared CI. Locations describe authorized roots. The checker never opens them.

## Repositories

| Repo | Location |
| --- | --- |

## Components

| Component | Kind | Repo | Path | Owner | Checks | CI |
| --- | --- | --- | --- | --- | --- | --- |

Use ui, api, service, worker, module, library or platform. Paths are repository-relative,
with forward slashes. Use a dot for the root. Name a responsible team or role. For each
component list extra local check suffixes and mandatory CI suffixes, separated by commas.
Use a dash for no extras. Use a dash for every CI cell in LOCAL. Tests are automatic.
A component with build,lint and linux gets comp.ID.build, comp.ID.lint and ci.ID.linux.
Add checks that run only once to the plan's Release table.

## Runtime and evidence

For each ID record stack and runtime versions, exact working directory, install, build,
lint, format, types, tests, health and startup commands. Include dependency and generated
file ownership, ports, example configuration, environment reference, CI job mapping,
data read/write ownership, migration responsibility and version source. Explain genuine
non-applicability for heterogeneous stacks. Preserve global checks and stricter CI.

## UI and ownership boundaries

Give each independently exercised frontend a distinct ui ID. Map roles, entry points,
supported platforms, test devices, contract clients and shared design-system ownership.
For modules in one process record permitted imports and shared transaction boundaries.
Identify every external consumer or system outside the authorized workspace and its
available evidence. Keep credentials, private URLs and user-specific paths out of examples.
