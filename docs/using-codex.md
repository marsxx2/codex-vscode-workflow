# Working with Codex

[First run](getting-started.md) · [Existing project](existing-project.md) · [Checker manual](../tools/codex_workflow/README.md)

Use the messages below in **Codex chat** with your project folder open. Choose one that reflects what you actually authorize. The terminal commands in the checker manual are for inspecting the records or coordinating a build by hand.

## Choose a task

### Plan without building

```text
Follow AGENTS.md. Use the named design roles to plan docs/product-overview.md.
Create only planning records. Run the plan check. Explain the first runnable
step, the tests and any open questions. Stop before implementation.
```

Expect requirements, a design, test coverage and a plan in `docs`. Review what the first slice delivers, who can edit each file and where progress must pause for your input. Planning does not need a graph refresh.

### Deliver one slice

Replace `S-01` with the actual eligible slice from the plan. Start at `S-00` for setup on a new project.

```text
Build and verify S-01 only under AGENTS.md with the named roles. Check
prerequisites and preserve my changes. Freeze the inputs, run required tests
and independent reviews, prepare any human test and stop at this boundary.
Show the changed files, evidence, startup steps and outstanding issues.
```

### Continue after an interruption

```text
Resume only the previously authorized work under AGENTS.md. Check the
current diff, active workers, saved progress, journal, frozen versions,
prior findings, remaining attempts, CI and direct human replies. Reopen
outdated checks. Continue eligible work and explain any blockers.
```

### Inspect a candidate without changing the project

```text
Verify the integrated candidate under AGENTS.md in isolated disposable copies.
Use fresh code_reviewer, qa and security roles. Give release QA only the
original brief, approved changes and isolated run location until its independent
inventory is sealed. Compare real behavior, tests and CI with the evidence.
Report findings in chat. No persistent edits, repairs or approval requests.
```

### Complete the entire approved project

This authorizes more work and can use substantially more account resources. Send it only if you want every approved slice completed.

```text
Deliver the whole project in docs/product-overview.md under AGENTS.md.
I authorize planning, local implementation, tests, repairs, documentation
and verification of every approved slice. Use the named roles, preserve my
work and respect mandatory CI and human decisions. Run fresh integrated
reviews. Show me the evidence, startup steps and any remaining blockers.
Do not push, merge or deploy.
```

On clients that offer [long-running goals](https://learn.chatgpt.com/docs/long-running-work), you can prefix this message with `/goal`. An ordinary chat works too. A goal grants no extra permission. Use the resume message if your session ends.

### Request the final hands-on test

```text
Recheck the full release against the original brief and the exact frozen
candidate. Confirm required automation, CI and fresh independent reviews.
If ready, validate the filled human test guide and record the request.
Show me the full version ID, steps, expected results, reset and reply choices.
Wait for the authorized tester's direct decision.
```

Use the exact reply in the resulting guide after testing. [Human testing](workflow/human-testing.md) covers changed versions and rejected results. Final acceptance always requires a human.

## Choose models

The settings below are the **requested** routing. Confirm availability and actual activity in the IDE. Some clients or accounts offer a different subset. A role name on its own cannot prove the model or effort used.

| Role | Responsibility | Model | Effort |
| --- | --- | --- | --- |
| Coordinator | Plan, sequence work and collect evidence | Astra | High |
| `product_analyst` | Trace the brief to testable requirements | Sol | High |
| `architect` | Design boundaries and contracts | Astra | High |
| `ux_designer` | Specify interactions and accessibility | Astra | Medium |
| `test_engineer` | Design and run independent tests | Sol | High |
| `implementer` | Build the assigned change | Sol | Medium by default |
| `platform_engineer` | Handle infrastructure when needed | Astra | High |
| `code_reviewer` | Review the complete change | Sol | High |
| `qa` | Exercise the running product | Sol | Medium |
| `security` | Model threats and review controls | Astra | High |

Astra means `gpt-6.3-astra`. Sol means `gpt-6.2-sol`. The implementer leaves effort unset so the coordinator can request high effort for complex, high-risk or redesigned work. The [project configuration](../.codex/config.toml) allows up to three open child threads in addition to the coordinator.

If your account lacks a model, make the following changes in a **private copy** before starting work. Check with your team before changing a shared routing policy.

1. Identify a supported model ID with the required reasoning settings using the [model guide](https://learn.chatgpt.com/docs/models) and the IDE selector. If you have one suitable model it can serve both groups.
2. In `.codex/config.toml`, change the quoted value of `model` for Astra or `default_subagent_model` for Sol as needed. Keep the quotes and existing permission settings.
3. In [the nine role files](../.codex/agents/), update every matching `model` entry too. A role's explicit setting overrides the default. Use **Edit → Find in Files** to search just `.codex` for the old ID. Keep the role names and effort rules.
4. Save and rerun the installation check. Start a new Codex chat. Verify the selected model, active permissions and actual role activity during planning. If a required setting cannot be honored, stop the affected work and record the limitation.

For a focused discovery check, ask Codex to start just the `architect` role in discovery-only mode, return its role name and close the child without edits. This consumes usage. Check the agent details for actual routing if available. Never infer that every role works from this one check.

See [custom subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and [configuration precedence](https://learn.chatgpt.com/docs/config-file/config-basic). A reviewer instruction to remain read-only is a procedural rule. Use an isolated read-only environment when you need enforced separation.

## Project choices

| Setting | Practical starting point |
| --- | --- |
| Architecture | `SINGLE_APP` for a small tool. See [architecture](workflow/architecture.md) for multiple apps, modules and services. |
| PlatformEngineer | `AUTO` uses the specialist when warranted. `ON` requires one for platform work. `OFF` leaves responsibility with core roles. |
| Mode | `LOCAL` for a local handoff. `RELEASE` requires named remote jobs and evidence. Keep mandatory remote checks even if an unrelated example uses LOCAL. |
| HumanTesting | `RISK_BASED` covers first journeys, first interfaces and sensitive changes. `EVERY_SLICE`, `MILESTONE` and `OFF` adjust intermediate tests. Explicit gates and final acceptance still apply. |
| Testers | Use approved alias and channel pairs such as `owner@chat`. Verify the actual person and message separately. |

## Optional tools

[Selective ECC guidance](workflow/ecc.md) chooses at most one verified skill per relevant assignment. Add `ECC OFF` to a prompt to skip it or `ECC MANUAL` to require an explicit choice. The six local adaptations require no upstream install.

[Graphify](workflow/graphify.md) can help locate callers and tests. The default AUTO threshold is 12 likely source files. Say `Graphify OFF` to avoid indexing. The coordinator must confirm any leads in source. The local checker and examples work without it.

For detailed procedures, see [design](workflow/design.md), [build and repair](workflow/build.md), [verification](workflow/verify.md) and [evidence records](../tools/codex_workflow/protocol.md).
