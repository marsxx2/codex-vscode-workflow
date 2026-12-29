---
name: ecc-security-review
description: "For a specific application control in design or independent security review. For Django controls use ecc-django-security alone."
metadata:
  source: "https://github.com/affaan-m/ECC/tree/main/skills/security-review"
  variant: "v6-local"
---

# Security review

Use only for the security role under the coordinator's assignment and ECC policy.
Stay within existing permissions, file ownership, checks and human decisions.
Use local synthetic data. Skip out-of-scope steps. Never delegate or approve.

## Trace one boundary at a time

- Identify the actor, tenant, protected object, operation and server-side decision
  for each changed flow. Include alternate entry points such as exports or workers.
  Record the rule from the brief, relevant implementation and expected denial.
- For an isolated local fixture compare an authorized user, a different owner
  and a signed-out user. Check response and resulting state. A refused request
  must leave the entity, queued work, cache and outbound notifications unchanged
  except for authorized audit events. Keep sensitive details out of errors.
- Review validated types and size limits, parameter binding, output encoding,
  CSRF controls for cookie-based writes, session expiry and resource limits where
  relevant. Confirm trusted identity comes from a verified session. Trace sensitive
  values through logs, telemetry and diagnostic artifacts. Use synthetic markers.
- Confirm secret handling, dependency and static checks cover the tested candidate.
  Reuse assigned results for the same phase and inputs. Never sign off from this
  list alone. No live targets, external scans, secret extraction or new services.

At design, describe tests and residual risks in the threat model. During review
stay read-only. Return each confirmed gap with location, impact, severity, observed
evidence and a precise retest. Distinguish assumptions and blocked observations.
