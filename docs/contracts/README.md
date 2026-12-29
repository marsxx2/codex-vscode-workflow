# Versioned contracts

Keep the design summary in docs/contracts.md. Put one concrete, versioned specification
per registry entry here. Prefer the project's existing machine-readable schema. If the
authoritative source lives elsewhere, use a pinned local copy or a versioned descriptor
with its source, immutable digest and verification command. Check for drift during builds.
Include transitive schema inputs in the frozen snapshot and verify generated clients.

Document the producer, consumers, transport, schema, examples, validation, authorization,
errors, timeouts, retry and idempotency rules, deprecation window and transition strategy.
For events include a stable event ID, version, partition or ordering key, replay, duplicates
and delivery semantics. For modules record allowed imports and supported call patterns.
Add accepted and rejected examples plus a test mapping to the compatibility record.
Use synthetic data. Keep prior versions while any supported consumer still uses them.
