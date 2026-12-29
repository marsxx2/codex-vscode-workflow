# Delivery plan

Template = SAMPLE
Testers = owner@chat

Mode = LOCAL

HumanTesting = RISK_BASED

Architecture = SINGLE_APP

PlatformEngineer = AUTO

Replace sample rows and notes. Remove the Template line. Set the approved Testers alias@channel pairs. Record baseline, authorized scope, plan revision, original
brief revision, approved changes, owners, environment, decisions, gaps and delivery target.
Use RELEASE for required remote CI. Pin every test target before dispatch.
Use exact case, one declaration per field at column one. Keep column names and outer pipes. Use comma-separated names and a dash for an empty list.
Write prose outside tables. Use plain IDs without backticks. Avoid vertical bars in cells.

For MULTI_APP, MODULAR_MONOLITH, MICROSERVICES or DISTRIBUTED add the Targets table
from [architecture](workflow/architecture.md) and fill the referenced records. Omit Targets
for SINGLE_APP. Set PlatformEngineer to AUTO, ON or OFF per [platform](workflow/platform.md).
Map UI components and contracts to every slice. Keep the coordinator's staffing rationale,
per-repository baselines and version identification method in Execution details.

## Slices

| Slice | Depends | Risk | Flags | Checks | CI |
| --- | --- | --- | --- | --- | --- |
| S-00 | - | NORMAL | setup | smoke | - |
| S-01 | S-00 | NORMAL | ui | persistence | - |

Use LOW, NORMAL or HIGH per docs/workflow/verify.md. Use setup for first install, ui for
interface changes, security for control-sensitive work, complex for deeper implementation,
qa to require additional QA and ci-block when listed jobs must pass before dependents.
Use S-00 for setup only. Each risk and flag can add mandatory checks. In Checks list unique lowercase extra
local check IDs. In CI list mandatory remote job IDs. Use short names with letters, digits,
dots, underscores or hyphens. Map IDs to actual commands or CI job names below.

Use platform for infrastructure work regardless of staffing policy. Use boundary and HIGH
when changing a contract. In multi-component modes qualify CI by component or system,
for example api.build or system.e2e. Component CI suffixes also come from the catalog.

## Human testing policy

Use RISK_BASED, EVERY_SLICE, MILESTONE or OFF. Final acceptance is always required.
Flag the first working product journey with journey and every user interface change with ui.
Use business for major workflows, calculation for complex rules, auth for identity and
permissions, material for changed approved behavior, milestone for a group checkpoint and
human for an explicit project requirement in any mode. Combine flags with commas.
Flag private, payment, migration, destructive or broad when applicable. These flags, auth and boundary require HIGH. Spot-check every actual diff against the verification policy.
Order the first UI of each app explicitly in RISK_BASED. List gate reasons, milestone
membership, tester, setup, approval channel and isolated test environment per checkpoint. A milestone must depend on all its group members. Make
downstream slices depend on it. Add a Milestones table per tools/codex_workflow/README.md for each flagged checkpoint. See docs/workflow/human-testing.md for the rules.

## Coverage

| Item | Source | REQ | AC | Slice |
| --- | --- | --- | --- | --- |
| B-01 | Start | REQ-01 | AC-01 | S-00 |
| B-02 | save | REQ-02 | AC-02 | S-01 |
| B-02 | save | REQ-02 | AC-03 | S-01 |
| B-03 | OUT: Export is excluded. | - | - | OUT |

Trace every obligation to one or more criteria. Repeat rows for multiple links. Give each
AC a single REQ and owning slice. OUT requires the OUT prefix and exact authorizing quote from the overview or docs/approved-changes.md.
Do not use OUT for unresolved, unimplemented or blocked requirements.

## Exclusions

| Item | Actor | Reference | Quote |
| --- | --- | --- | --- |
| B-03 | owner | chat:scope-thread:exclude-export | Export is excluded. |

Replace this illustration with the independent direct exclusion decision of an authorized
tester. Omit this section if there are no exclusions. Source cells above must quote a
distinctive exact excerpt from the original overview or approved changes, including case.

## Release

| Checks | CI |
| --- | --- |
| - | - |

List additional release checks and required jobs. The final run also includes all slice
checks and jobs. RELEASE requires at least one named remote job across these tables.
In LOCAL keep both CI columns empty with a dash. Record optional CI separately.

## Inapplicable

| Check | Basis |
| --- | --- |

Only remove a technically inapplicable default with a documented project-wide basis,
for example types with no type system. Allowed defaults are build, format, lint, types and
dependency-audit. Missing tooling never qualifies. Explicit requirements always take priority.

## Execution details

For each slice record outcome, risk basis, prerequisites, contract revision, relevant paths,
writer per file, shared resources, test fixtures, review triggers, rollback and progress links.
Include any required visual targets and reference locations. Describe dependencies' CI rules.

When relevant note a confirmed runner or language and the assignment it affects.
Preserve any user restriction on ECC. Keep optional skills out of Flags and Checks.

## Checks and evidence

Map each default and extra check to a command or observable procedure, required environment,
expected output, owner and evidence location. Include controls, secret detection, dependency
audits, static analysis, failures, recovery and cross-feature journeys as applicable.
List exact CI names, source of evidence and how the candidate is identified.
Document exclusions, evidence for each OUT decision and unresolved decisions here.

## Optional planning details

See [record sequence](../tools/codex_workflow/protocol.md) for the optional Context,
CI order and Grouping tables. Use one distinct item per obligation. Confirm every source
word or explicitly account for context. Record parallel CI exceptions before execution.

## Test targets

| Check | Command |
| --- | --- |
| tests | unittest discover -s tests -p test*.py |

Pin the exact runner command for tests and each comp.ID.tests before dispatch. Replace sample values. Bind shared commands to distinct target results.
