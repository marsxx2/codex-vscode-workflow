# Selective ECC for the coordinator

Skip ECC for discovery, ordinary questions, copy edits, unrelated work and QA's initial
release brief inventory. Skip immediately for ECC OFF. These are optional local skills.
No plugin, installation, extra agent or separate verification pass is needed.

## Match one assignment

Confirm the relevant component, approved stack and main risk from the design and
actual files. A runner elsewhere in the repository is insufficient. Choose one row
at most. For example, choose migration for a Go backfill, browser for a Playwright
journey written in Python, and Django alone for its access controls.

| Assigned role | Work | Stack option | Local skill |
| --- | --- | --- | --- |
| architect or implementer | migration | omit | ecc-database-migrations |
| test_engineer or qa | browser | `--stack playwright` | ecc-e2e-testing |
| test_engineer | tests | `--stack pytest` | ecc-python-testing |
| implementer | code | `--stack go` | ecc-golang-patterns |
| security | controls | `--stack django` | ecc-django-security |
| security | controls | omit for other stacks | ecc-security-review |

From the coordination root run `python -B tools/codex_workflow/ecc.py route ROLE WORK`
with the stack option above. Use migration only for relational schema changes and
backfills, controls for a specific application control. A Django review uses this command.

```sh
python -B tools/codex_workflow/ecc.py route security controls --stack django
```

AUTO is the default. Forward a prompt restriction with `--mode MANUAL` or `--mode OFF`.
In MANUAL route only a user-selected skill, adding `--request ecc-django-security`
or the exact name requested. The stricter of project and run settings applies.
On resume retain the restriction and confirm the task still matches.

- **USE** — Pass only the name, project path and digest in the ordinary assignment.
  Have the assigned role consult that verified file once within its existing authority.
  Respect client-disabled skills and avoid same-name copies. QA must independently
  inventory the original brief before reading any guidance at release.
- **SKIP** — Continue without a substitute. Never divide work to load more skills.
- **FALLBACK** — If Python, the router or a skill is missing, changed or untrusted,
  continue the standard workflow. Disclose relevant gaps. Flag any explicitly required
  skill that is unavailable and continue unaffected work.

Reuse the verified excerpt only inside its unchanged assignment. Avoid running doctor per task.
Record actual use or material fallback in the scope report, or chat for verification
alone. Keep all project checks, independent reviews, ownership, permissions, risk
and acceptance rules. A skill cannot authorize changes or count as evidence. No
automatic installs, commits, coverage mandates or extra test loops.

See [settings and source notes](ecc-reference.md) only for configuration, manual
examples or an explicitly requested local ECC reference.
