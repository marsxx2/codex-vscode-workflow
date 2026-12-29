# ECC settings, examples and sources

See [the short routing guide](ecc.md) for the assignment matrix. Normal builds can skip this file.

## How routing works

AUTO is a coordinator instruction. Each skill sets `allow_implicit_invocation: false`
in its local agents/openai.yaml, so selection is explicit. The helper validates a
match and prints the project path. It does not start an agent or change client
settings. Project OFF prevents workflow routing. It cannot hide a skill in the
picker or prevent a person from invoking it separately. Avoid direct invocation
when running an OFF comparison.

## Policy and examples

The [project policy](../../tools/codex_workflow/ecc-policy.json) selects AUTO,
MANUAL or OFF. The default is AUTO with an empty disabled list. MANUAL requires
an explicit user selection for the matching role and task. OFF prevents routing.
A prompt may narrow the policy for one run. Forward that preference via `--mode`.
The stricter mode wins. Never invent a user request to activate MANUAL.

To keep automatic routing except for Go, replace the policy with this object.

```json
{
  "mode": "AUTO",
  "disabled": ["ecc-golang-patterns"]
}
```

Try these from an unchanged template. The first selects Django, the second prints
the requested pytest guide, and the last skips the assignment.

```sh
python -B tools/codex_workflow/ecc.py route security controls --stack django
python -B tools/codex_workflow/ecc.py route test_engineer tests --stack pytest --mode MANUAL --request ecc-python-testing --show
python -B tools/codex_workflow/ecc.py route implementer code --stack go --mode OFF
```

Example assignment after a successful browser match

> test_engineer, cover S-04 / AC-06 in the assigned storefront Playwright tests.
> Use ecc-e2e-testing at .agents/skills/ecc-e2e-testing/SKILL.md only.
> Verify the 5 to 2 refresh and denied write using isolated fixtures.
> Report observed results and any missed coverage. Leave production files alone.

Append the digest printed by your run. For reporting, one sentence is enough.
For example, a tester might record that a fresh browser context exposed stale
stock, then link the failing AC-06 observation. Avoid claiming a benefit from
selection alone.

## Optional reference from a local ECC copy

Only if the user provides an authorized local ECC checkout and wants more detail,
add `--reference` and its root to a matching route. Use this in the same assignment
only. Example for a checkout in a sibling folder named ECC

```sh
python -B tools/codex_workflow/ecc.py route implementer code --stack go --reference ../ECC
```

The helper reads only `skills/<upstream-name>/SKILL.md` below that root and prints
one matching section. It ignores the rest of the file and never runs upstream
commands or installs anything. An absent or changed excerpt gives REFERENCE SKIPPED.
The bundled adaptation stays usable. Treat examples as reference data. Keep the
checkout outside the project, Graphify index, handoff and candidate manifests.

## Provenance and maintenance

Adaptations were prepared on 2026-12-27 from the upstream main-branch documents
linked below. These URLs can change. The [lock file](../../tools/codex_workflow/ecc-lock.json)
records SHA-256 digests of both local files per skill and the one optional upstream
section. File hashes use UTF-8 without BOM and LF endings. Section hashes also ignore
blank lines and trailing whitespace, ending before the next heading. They detect
drift against a reviewed project copy. They do not authenticate the repository.

| Upstream source | Bundled emphasis | Optional section topic |
| --- | --- | --- |
| [database-migrations](https://github.com/affaan-m/ECC/blob/main/skills/database-migrations/SKILL.md) | Synthetic compatibility and backfill rehearsal | Expand and contract |
| [e2e-testing](https://github.com/affaan-m/ECC/blob/main/skills/e2e-testing/SKILL.md) | Reliable waits and fresh-client assertions, no silent skips | Captures |
| [security-review](https://github.com/affaan-m/ECC/blob/main/skills/security-review/SKILL.md) | Local control checks and denied side effects | Security checklist |
| [python-testing](https://github.com/affaan-m/ECC/blob/main/skills/python-testing/SKILL.md) | Isolated pytest cases, project coverage rules | Parametrization with IDs |
| [golang-patterns](https://github.com/affaan-m/ECC/blob/main/skills/golang-patterns/SKILL.md) | Cancellation, cleanup and error identity | Error wrapping |
| [django-security](https://github.com/affaan-m/ECC/blob/main/skills/django-security/SKILL.md) | Queryset scope, object permissions and sessions | Django checklist |

Keep the [MIT notice](../../THIRD-PARTY-NOTICES.md). Update deliberately. Review the
changed files and source section, recalculate only the corresponding entries using
`digest`, `read` and `section` from ecc.py, then run `ecc.py doctor` and the
[offline suite](../../CONTRIBUTING.md). Compare the changed guidance on the same synthetic task with ECC OFF and AUTO. Do not automatically trust a
changed file by refreshing its digest. No upstream update is required for normal use.

The helper returns 0 for a successful diagnostic, USE or SKIP, 1 for a local
validation failure and 2 for invalid arguments. These codes never determine
the product's acceptance state. See [Codex skill documentation](https://learn.chatgpt.com/docs/build-skills)
for local skill discovery and invocation settings.
