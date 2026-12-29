# Optional platform engineer

The platform_engineer role covers local infrastructure and delivery tooling. It is
available in every architecture. Select its policy in the prompt or brief and record
one PlatformEngineer field in docs/plan.md. A staffing choice never reduces required tests.

| Setting | Coordinator action |
| --- | --- |
| AUTO | Default. Use the specialist when orchestration, CI, migrations, observability or recovery warrant it. For an unavailable optional role record the gap and assign the work to architect and implementer |
| ON | Require the specialist for marked platform work. Identify at least one platform slice. If unavailable hold affected work, record the blocker and continue independent tasks |
| OFF | Do not spawn this specialist. The architect designs the environment and an assigned implementer owns the setup |

## Assign work

1. Mark a slice with platform for environment, orchestration or CI implementation in any
   policy. Record the decision, exact owners, relevant files, dependencies and evidence.
   Use security and HIGH risk triggers independently. A routine app needs no extra role.
2. For design, give the specialist ownership of docs/environments.md after agreement on
   service boundaries. The architect retains the catalog, contracts and compatibility rules.
   The coordinator resolves conflicts. Without a specialist, the architect owns the environment.
3. For authorized builds assign only agreed local setup, example configuration, test
   harness infrastructure, CI definitions and runbooks. Prefer existing scripts. No
   particular container platform, tool installation or hosted service is implied.
4. Count the role inside the three-agent limit. A typical wave includes platform_engineer,
   one implementer and test_engineer. Close finished threads before client work or fresh
   reviews. Serialize shared manifests, locks, migrations and ports.
5. Record platform.verify for every marked slice. An independent tester must reproduce
   startup, readiness, fixture isolation, failure diagnostics and safe shutdown or recovery
   in a clean copy. For ON also supply platform.engineer evidence of the specialist's
   actual contribution. Use the same source ID on its slice assignment and platform.engineer, with references to additional logs behind that ID. At release verify the integrated procedures and role evidence.
   These checks do not replace security, QA, code review, CI or human acceptance.

## Boundaries

Use local isolated fixtures and safe defaults. No live infrastructure changes, credentials,
publishing, deployment, paid services, destructive operations or protected settings changes.
Do not self-approve. Missing required evidence remains a blocker. A schema checker can
verify the presence of a record. The coordinator verifies actual participation and results.
