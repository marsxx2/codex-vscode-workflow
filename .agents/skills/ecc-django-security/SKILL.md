---
name: ecc-django-security
description: "For security design or review of Django or Django REST Framework controls. Covers the general control check for this assignment."
metadata:
  source: "https://github.com/affaan-m/ECC/tree/main/skills/django-security"
  variant: "v6-local"
---

# Django security

Use only for the security role under the coordinator's assignment and ECC policy.
Stay within existing permissions, file ownership, checks and human decisions.
Use local synthetic data. Skip out-of-scope steps. Never delegate or approve.

1. Trace each protected route through middleware, view, queryset, serializer
   and write. Confirm server-derived user and tenant scope for list, detail,
   export, creation and update. Verify ownership fields cannot be reassigned
   by ordinary clients. Check object permissions and collection filtering separately.
2. Use synthetic fixtures for an owner, another tenant and an anonymous visitor.
   Compare visibility and writes. A denied change must leave rows, jobs and
   notifications unchanged. Preserve the expected 403 or 404 behavior from the
   contract. For session-backed writes check CSRF with enforcement enabled in
   the test client. Confirm successful and rejected flows.
3. Inspect the intended settings profile without revealing secret values. Check
   debug mode, allowed hosts, trusted origins, proxy assumptions, session and
   CSRF cookie transport, and password policy against project requirements.
   Keep development exceptions separate from release settings.
4. Confirm query parameters are bound, untrusted template data stays escaped
   for its output context and uploads are limited and safely served. Check
   error responses, audit logs and telemetry for private fields. Retain all
   required dependency, secret and static checks on the frozen candidate.

At design specify the test matrix. During review stay read-only. Record route,
role, resource owner, expected and observed effects, evidence, severity and
retest. Flag any missing middleware or real integration coverage. Never use
live accounts, change protected settings or rely on this list for acceptance.
