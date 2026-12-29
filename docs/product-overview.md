# Product overview

Replace these questions with your brief. Mark unknowns and genuine exclusions explicitly.
Use synthetic examples. Short answers are fine. Keep approved changes dated and traceable.

## Problem and intended outcome

Who has the problem? What should they accomplish? What observable result means success?

## People and permissions

List the roles. What can each see, create, change, export and delete? What is forbidden?
What account, sign-in, sharing or tenant boundaries matter?

## First release

List must-have journeys in priority order. Include entry points, actions and visible results.
Separate optional ideas, future work and explicit exclusions from required scope.

## Business rules

Describe states, allowed transitions, calculations, limits, rounding, dates and time zones.
What happens on invalid input, retries, duplicate actions or concurrent edits?
Give one example with exact inputs and expected results for each important rule.

## Data and dependencies

What information is collected, stored, transferred, retained or deleted? List integrations,
ownership, import/export formats and restrictions. Omit credentials and private data.
Which integrations must be real? Identify any approved substitutes and where they may be used.

## UI and visual direction

Which devices, screens, sizes, languages and accessibility targets matter? List references
or provided assets, brand guidance, hierarchy, typography, colors and key interactions.
Describe a loading, empty and error state. Mark this section inapplicable for a non-UI product.

## Constraints

Describe existing code, preferred stack, deployment environment, reliability, privacy,
performance, cost and schedule requirements. Identify hard limits and measurable thresholds.

## Acceptance examples

Give a concrete success, an important failure and a recovery path. Include a denial if roles
differ. Describe one journey that crosses features, including persisted state when relevant.
What must a person see, and what must remain unchanged?

## Open decisions

What needs owner approval? What is undecided? Identify any choice that blocks a specific feature.

## Architecture and ownership

Which frontends, backend services, modules, workers and repositories are in scope?
Describe owners, writable paths, shared packages, data ownership, client platforms,
supported version combinations, startup dependencies, API and event contracts. Which
applications ship independently? Which released clients must remain compatible?
Identify outside consumers, permitted substitutes and how to verify them.

Choose SINGLE_APP, MULTI_APP, MODULAR_MONOLITH, MICROSERVICES or DISTRIBUTED, or let
the coordinator infer the smallest fitting mode. Choose PlatformEngineer AUTO (default),
ON for a required specialist or OFF to keep infrastructure with the core roles.
Name any required local orchestration, readiness, observability, isolation, migration,
outage, retry, consistency and recovery tests. Give observable limits when they matter.
For a multi-app product include a journey across clients, roles and persisted state.

## Technical autonomy

Keep or edit this suggested delegation. Codex may choose and document reversible technical
details within the constraints above, including structure, frameworks, local dependencies,
schema design, APIs, testing tools, UI components and development tooling. Existing policies
still apply. Do not assume approval for scope changes, paid services, production access,
destructive operations, irreversible migrations or new data sharing.

## Delivery and setup

New or existing repository? Specify supported operating systems, runtimes, package managers,
distribution format, dependency rules and offline needs. May Codex choose the stack?
What should a new user install, start and do from a clean copy? Give sample input and output.

Choose LOCAL for local handoff or RELEASE for required remote CI evidence. LOCAL is the
default unless external checks are required. Name the provider, required jobs, any jobs
that block dependent work and how evidence will be supplied. Distinguish authoring CI
files from actually requiring a remote run.

## Human testing

Choose RISK_BASED (default), EVERY_SLICE, MILESTONE or OFF for intermediate human tests.
Name the authorized tester or role, where feedback will be given, milestone groups and
any must-review features. Which platforms and synthetic workflows should the guide cover?
What can run in parallel without disturbing the test version? Final acceptance of the
integrated product always requires your explicit decision.

## Release boundary

Which features must work together? List mandatory checks, environments, integrations,
migration or rollback conditions and any required documentation or packaging.

## Definition of done

Keep or edit these outcomes and add project-specific thresholds.

- Every required journey and business rule works, including important failures.
- The running product matches this brief and its approved changes. No unapproved substitutes.
- The README works from a clean copy with synthetic examples.
- Required tests, independent reviews, security checks and applicable UI inspections pass.
- Evidence covers each acceptance criterion and the original brief. Required CI is confirmed.
- Required slice decisions and explicit final human acceptance match the tested versions.
- Known limitations and supported setup, startup, test and recovery steps are documented.
