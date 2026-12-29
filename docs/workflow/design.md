# Design from the original brief

Coordinator only. Read repository guidance and docs/product-overview.md. Record the starting
revision, local work including new files, tools and constraints. If the brief is a blank
questionnaire, request the product, users and essential journeys before inventing scope.
Use delegated reversible choices. Ask for material unresolved decisions together. Defer
only affected work. Preserve the original brief and a dated record of approved changes.

Select the architecture and PlatformEngineer policy under [architecture](architecture.md)
and [platform](platform.md). Record any existing repository-specific restrictions and
the first interface of each application. Preserve the actual architecture unless a change
is in scope. Read [multi-app](multi-app.md) or [microservices](microservices.md) as applicable.

Once the affected component and tools are known, use [ECC routing](ecc.md) for
relevant architecture, test and threat-model assignments only. Treat the resulting
ideas as proposed scenarios. Keep the approved brief as the scope boundary.

For existing approved work reuse checked design sections whose sources, interfaces,
risks and environment are unchanged. Reopen only affected design roles. New designs
follow the sequence below. Do not skip mandatory build or independent review roles.

1. Ask product_analyst for docs/requirements.md. Check each distinct source obligation,
   including setup, constraints and explicit exclusions. Follow B-xx → REQ-xx → AC-xx.
   Keep an exact, distinctive source excerpt per B item and its location. Review uncovered source text and split compound requirements into separate testable items. Explain genuine context using the [record sequence](../../tools/codex_workflow/protocol.md). Keep stable IDs on revision.
2. Ask architect for docs/design.md and docs/contracts.md. For UI also ask ux_designer
   for docs/ux.md in parallel. Resolve discrepancies, name the contract revision and
   freeze interfaces before dividing code. Include observable visuals and screen sizes.
   For multiple components include the catalog, contract registry, pinned specs, environment
   and compatibility records. Use the optional platform role for the environment when selected.
   Define ownership and version support before assigning cross-repository changes.
3. With stable interfaces run security and test_engineer in parallel for docs/threat-model.md
   and docs/test-plan.md. Reconcile controls, mandatory scans, fixtures and untested criteria.
4. Own docs/plan.md. Start from docs/plan-template.md. Link authoritative definitions by ID.
   Remove the sample marker. Define real Tester aliases in Testers, add the Exclusions table with direct reference and matching quote for every OUT, and declare Milestones when applicable.
   Include every approved item and exclusion, release conditions, exact local checks and
   remote job names, test environment, prerequisites, paths, shared writers and recovery.
   Make each slice a runnable outcome. Before scheduling separate LOW waves, check for one outcome with the same dependencies and environment. Group changes only inside one authorized outcome with the same writer boundary, rollback, risk, checks and human gate. Keep every AC and independent review. For declared candidates run `python -B tools/codex_workflow/dispatch.py groups` before any work. Split on uncertainty. Separate risky work.
   A new project starts at S-00 with setup and an observable smoke AC. Reuse existing setup.
5. Read docs/workflow/human-testing.md. Record HumanTesting, testers, flags, first
   journey, first UI per application, test environments and any milestone boundaries. Ensure
   dependent work cannot bypass a group checkpoint. Show planned human tests to the user.
6. Apply docs/workflow/verify.md to determine risk and reviewers. Validate dependency order,
   coverage, scope, assumptions, commands and tools. Run
   `python tools/codex_workflow/check.py plan`. Fix gaps before the affected build.

## Existing code and dependencies

Use docs/workflow/graphify.md for optional local lookups in an established project.
Skip an empty repository. During an authorized whole-project build the coordinator may
sync once before planning existing code. For a planning-only request use fresh read
commands or direct inspection. Have architect verify cross-slice dependencies and
shared files in source before freezing boundaries. The source of product scope remains
the original brief. Capture only confirmed impact in the plan. Keep cache IDs out of it.

## Delivery choice

Use LOCAL for local handoff unless the user, brief or project requires remote checks.
Generate requested CI configuration and test local equivalents in either mode. A request
for a CI file alone does not require a remote run. Preserve every existing mandatory gate.

Use RELEASE when external evidence is required or RELEASE mode is requested. Name required
jobs and the authorized source of evidence. If the required provider or jobs are unknown,
clarify that decision and continue eligible local work. Mark only explicit intermediate CI
prerequisites with ci-block. Require all mandatory jobs again on the final candidate.
Never push to obtain evidence or quietly downgrade RELEASE to LOCAL.

For an existing plan compare original sources, decisions and the actual tree. Reconcile
changes with their owners, invalidate affected evidence and preserve earlier failures.
A plan-only request ends here. Whole-project authority covers the in-scope plan and build.
