# Codex Workflow for VS Code

[![Workflow checks](https://github.com/marsxx2/codex-vscode-workflow/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/marsxx2/codex-vscode-workflow/actions/workflows/checks.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Turn a project brief into small, testable changes with Codex. The workflow gives each task an owner, asks separate reviewers to check the work and keeps a record of what you tested. You decide whether to accept the result.

**[Start here if you're new to VS Code](docs/getting-started.md)** · [Use an existing project](docs/existing-project.md) · [Copy a prompt](docs/using-codex.md) · [Release notes](CHANGELOG.md)

This is a community project template for the OpenAI Codex extension. It runs in a project folder. There is no service to host, and the workflow never publishes your application.

## Try it without an account

1. Download the release ZIP and extract it into a new folder. In VS Code, choose **File → Open Folder**. Open the folder with `AGENTS.md`, `docs` and `tools` side by side.
2. Review the project before trusting it or running code. Install [Python](https://www.python.org/downloads/) if needed. Python 3.12 or 3.13 is recommended. The tools use the standard library.
3. Choose **Terminal → New Terminal**. Run the command for your computer.

**Windows**

```powershell
py -3 -B tools/codex_workflow/verify_install.py
```

**macOS or Linux**

```sh
python3 -B tools/codex_workflow/verify_install.py
```

Look for **Local checks passed.** The check reads the role files, checks the enabled skills and exercises both example plans. It leaves your project brief alone.

## Build your first project

1. In a **private working copy**, install the [OpenAI Codex extension](https://marketplace.visualstudio.com/items?itemName=openai.chatgpt), sign in and [check model availability](docs/getting-started.md#4-connect-codex).
2. Replace the questionnaire in [docs/product-overview.md](docs/product-overview.md) with your idea. The [first project walkthrough](docs/getting-started.md#5-try-a-small-project) includes a complete example.
3. Open a new Codex chat in the project folder. Paste this message.

```text
Follow AGENTS.md. Use the named design roles to plan docs/product-overview.md.
Create only planning records. Run the plan check. Explain the first runnable
step, the tests and any open questions. Stop before implementation.
```

4. Review the generated `docs/plan.md`. When you're ready, [authorize setup, test the result and decide what happens next](docs/getting-started.md#6-review-the-plan-and-build-in-stages).

Codex usage depends on your account. Multiple agents can increase usage. Keep personal data, secrets, test results and working records out of public copies. [Read the security notes](SECURITY.md) before using real code.

## What the workflow does

| Stage | What you get |
| --- | --- |
| Plan | Requirements linked to the original brief, a design and an ordered list of small deliverables called slices |
| Build | A recorded assignment for each worker, a list of changed files and a frozen copy of the version to test |
| Verify | Tests, independent reviews, any required remote checks and a guide for hands-on testing |
| Decide | A decision tied to one version and a record you can use to resume work |

The coordinator can use nine named roles, with up to three child threads open at once. The workflow supports a single app, multiple clients, modular monoliths and distributed services. Start small. The [catalog](tools/codex_workflow/examples/multi-app/plan.md) and [order processing](tools/codex_workflow/examples/distributed/plan.md) examples illustrate larger plans.

## Reference

- [Prompts, roles and options](docs/using-codex.md) covers planning, verification, resuming and optional integrations.
- [Checker commands](tools/codex_workflow/README.md) and [record sequence](tools/codex_workflow/protocol.md) explain the tools behind a build. A passing check cannot authenticate a person or approve a release.
- [Troubleshooting](docs/getting-started.md#troubleshooting) explains common setup and status messages.
- [Contributing and offline tests](CONTRIBUTING.md) explains how to check changes to the workflow itself.
- [Code of conduct](CODE_OF_CONDUCT.md) covers community expectations and how to report a concern.

Independent community project. No affiliation with or endorsement by OpenAI or Microsoft. Distributed under the [MIT License](LICENSE). The six adapted ECC skills retain their [upstream notice](THIRD-PARTY-NOTICES.md).
