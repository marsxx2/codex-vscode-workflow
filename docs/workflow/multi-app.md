# Multiple frontends sharing a backend

## Plan by journey

Give each web, admin, partner or mobile application its own ui component. Record shared
libraries, API clients and design tokens with one writer each. Map roles to apps, allowed
and denied actions, supported devices, sign-in boundaries and data visibility. Name each
application's first working UI and the end-to-end handoff in the plan.

For a stock change, use one API fixture and separate operators and shoppers. Confirm an
operator can change stock, a shopper cannot write it, and the storefront and mobile app
show the same value after the specified refresh. Test offline and stale state where supported.
Verify a rejected operation leaves shared state unchanged. Keep one acceptance criterion
owner per observation and link related criteria across slices.

## Build and verify

- Freeze provider contracts before parallel client work. Update generated clients and
  shared lockfiles once through the assigned owner. Give independent writers disjoint paths.
  Work in waves within the three-agent budget. Test each client against the real local API.
- For each UI target record visual and accessibility checks, startup, device, role and
  end-to-end results. Inspect loading, empty, error, retry and success states. Confirm
  focus, keyboard, clipping, contrast, localization and touch behavior as applicable.
  Keep distinct evidence for each app even when tests run in one command.
- For a changed API test every supported consumer and version in docs/compatibility.md.
  Include a previous mobile client where it remains supported. Test authentication expiry,
  authorization denials and schema evolution. Track unavailable platforms as blockers
  when required. A browser viewport cannot establish native mobile behavior.
- Under RISK_BASED obtain human acceptance on the first interface of every application.
  A combined demonstration can cover several named interfaces on the same candidate.
  Later UI slices for the same app must depend on that first checkpoint, directly or
  transitively, or carry an explicit human flag. Keep unrelated applications eligible.
  Preserve the other human policies and mandatory final approval.
- In the human guide list each app, entry point, synthetic role, exact actions, expected
  outcomes and reset. Include a real cross-client transition at final verification.
  Isolate previews, ports, accounts and data while other work continues.

See the [catalog plan](../../tools/codex_workflow/examples/multi-app/plan.md) and
[architecture instructions](architecture.md).
