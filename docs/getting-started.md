# Your first project with Codex

You'll try an example that leaves your files alone, then ask Codex to plan a tiny greeting program. The example works offline. The chat steps need internet access and a Codex-enabled account.

**Already have a project?** Start with [the merge guide](existing-project.md). Keep this template separate from any live project until you've tried the local checks.

## 1. Install the basics

1. Download [Visual Studio Code](https://code.visualstudio.com/download) for your computer. Run the installer or move the application into Applications on a Mac. Open **Visual Studio Code**.
2. Install [Python 3](https://www.python.org/downloads/) if needed. Use 3.12 or 3.13 for the tested setup. The tools require 3.9 or newer. On Windows, enable the Python launcher or the option to add Python to PATH if offered. On Linux, your system's software manager can install Python 3.
3. Close and reopen VS Code after installing Python. You won't need a package manager, a separate Python extension, GitHub credentials, an API key or Graphify for the offline example.

## 2. Open the right folder

1. If you already have a ZIP, use it. On GitHub, open **Releases**, choose the version and download its ZIP. **Code → Download ZIP** gives the current branch, which may have newer changes.
2. Extract the ZIP. On Windows, right-click it and choose **Extract All**. On macOS, double-click it. On Linux, choose **Extract Here** or the equivalent in your file manager. Choose a short, local path outside any other repository.
3. Keep the original ZIP as a clean backup. Use a separate private folder for this exercise. In VS Code choose **File → Open Folder**. Select the folder containing `AGENTS.md`, `README.md`, `docs` and `tools` together. A second folder with the same name may be inside the first one.
4. In the left-hand Explorer, expand `tools` and find `codex_workflow`. Look for `.codex` and `.agents` at the top level. A leading dot can hide a folder in a file manager. Extracting the entire ZIP keeps these folders together.
5. Start in [Restricted Mode](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust) if the project is unfamiliar. Review [AGENTS.md](../AGENTS.md), [the configuration](../.codex/config.toml), [roles](../.codex/agents/), [skills](../.agents/skills/) and [scripts](../tools/codex_workflow/). Ask a trusted person to help review unfamiliar code. Trust only this folder when you're comfortable running it.

## 3. Check your installation

Choose **Terminal → New Terminal**. A terminal is a panel where you type a command and press Enter. Use the block for your computer. Run each line separately. Leave the terminal open for later.

**Windows**

```powershell
py -3 --version
py -3 -B tools/codex_workflow/verify_install.py
py -3 -B tools/codex_workflow/check.py --example distributed status
```

**macOS or Linux**

```sh
python3 --version
python3 -B tools/codex_workflow/verify_install.py
python3 -B tools/codex_workflow/check.py --example distributed status
```

If `python --version` works and reports a suitable Python 3, you can use `python` in place of `py -3` or `python3`. The `-B` option prevents Python from leaving bytecode files.

The first line shows your Python version. The second should find nine role files, list six skills marked `OK` on a fresh copy, check two example plans and end with **Local checks passed.** The third should print the following.

```text
S-00 - ELIGIBLE / no saved report
S-01 - WAITING FOR S-00
S-02 - WAITING FOR S-01
release - WAITING FOR S-00, S-01, S-02
```

Each S number is one small unit of work, called a **slice**. Setup can start. Later slices need earlier work to pass. The last line covers the whole product. The example only displays a sample plan's status. It runs no application, starts no agents and makes no approval.

To see the planned checks, repeat the last command with `plan` in place of `status`. To see the other example, change `distributed` to `multi-app`. For a more thorough installation check, see [the full offline suite](../CONTRIBUTING.md#run-the-offline-tests).

## 4. Connect Codex

1. Open **Extensions** in VS Code. Search for `@id:openai.chatgpt`. Verify the publisher is OpenAI, then install [Codex](https://marketplace.visualstudio.com/items?itemName=openai.chatgpt). Select the Codex icon and sign in with an account that has access. Follow the browser prompt if one opens. Never put credentials in the project.
2. Work in a local chat with this folder open. Review any Codex project trust prompt separately. [Codex project settings](https://learn.chatgpt.com/docs/config-file/config-basic) apply to trusted projects. The template requests edits inside the workspace and permission prompts when needed. Keep stricter organizational settings.
3. Check the model selector under the message box. The template specifies `gpt-6.3-astra` and `gpt-6.2-sol` with medium and high reasoning settings. If either model is unavailable, follow [the model instructions](using-codex.md#choose-models) before starting. Check account usage limits. Each extra agent uses your account's resources.
4. Start a new chat. To check the instructions before making edits, paste the message below into **Codex chat**, not the terminal.

```text
Read the project guidance only. Which AGENTS.md applies, how many child
threads may be open, and who gives final acceptance? Do not start agents,
edit files or run product commands.
```

Expect the project's instructions, at most three open children and a direct human decision. This checks understanding. During planning, also inspect actual agent activity to confirm that the required roles can run. If a required role cannot run, pause dependent work.

## 5. Try a small project

Use a fresh private copy. In the Explorer, open [docs/product-overview.md](product-overview.md). Select all the questionnaire text, including the opening instruction, replace it with the text below and save with **Ctrl+S** or **Command+S**. Keep the filename unchanged.

```text
Build one local Python 3 command-line program for a beginner.
Use only the Python standard library. Keep all product data local.
Running greet.py with --help must show how to supply a name.
Running greet.py with Mina must print Hello, Mina! and exit successfully.
For an empty or all-space name, print "Enter a name." and exit with code 1.
A valid name must work immediately after a failed attempt.
Include automated tests and a README with startup and test commands.
Use LOCAL delivery and RISK_BASED human testing.
I will test as owner in this chat. Use owner@chat in the plan.
```

For your own project, answer the questionnaire in plain language instead. Give examples of success and failure. State any limits, who can test and where they will respond. Use invented data. Keep the source brief and dated changes privately. An explicit exclusion needs a separate, direct decision by an authorized tester.

In the **Codex chat**, send this message.

```text
Follow AGENTS.md. Use the named design roles to plan docs/product-overview.md.
Create only planning records. Run the plan check. Explain the first runnable
step, the tests and any open questions. Stop before implementation.
```

If Codex asks a question, answer only what you can decide. For example, decide whether to trim spaces around a valid name. Planning can create files under `docs`. It should leave the application unbuilt.

## 6. Review the plan and build in stages

Open `docs/plan.md`. Check that setup, the greeting, invalid input and recovery are covered. Match each requirement to a test. Look for the right tester, delivery mode, expected files and commands. Ask Codex to correct any omissions before you authorize edits.

To inspect your actual project in the terminal, leave off `--example`. The rest of this guide uses `python3`. **Windows users can replace it with `py -3`.**

```sh
python3 -B tools/codex_workflow/check.py plan
```

A filled plan lists the architecture, delivery mode, slices, checks and human checkpoints. Investigate any `REVIEW` or `HOLD`. A readable plan still needs your judgment. If you accept the setup scope, send this in **Codex chat**.

```text
I authorize local setup S-00 only under AGENTS.md. Use the named roles.
Initialize new workflow records once. Preserve existing work. Implement
and independently verify setup, including a clean start, a smoke test and
README instructions. Show me how to run it and stop after S-00.
```

For a new build, the coordinator creates recovery records from the templates and initializes a journal once. Keep the journal and backups. You don't need to run the initialization commands yourself. If setup is blocked, inspect the reason before continuing.

To see what is available next, run in the **terminal** after the coordinator has prepared the records.

```sh
python3 -B tools/codex_workflow/check.py status --brief
```

When ready, authorize only the next eligible slice by its actual ID. For example, if the next slice is S-01, send this in **Codex chat**.

```text
Build and independently verify S-01 only under AGENTS.md. Preserve my work,
run the required checks, show the evidence and prepare any required human
test. Stop before the next slice. No publishing or deployment.
```

Repeat with each approved slice. For the integrated check, ask Codex to verify the whole approved product, perform fresh independent reviews and prepare the final test. Use the [prompt guide](using-codex.md) for broader authority or an interruption.

## 7. Try the result and reply

Use the exact test copy and startup instructions in the guide Codex gives you. A **candidate** is the specific version being tested. The long identifier starting with `v64-` ties the decision to that version. For the greeting example, after the feature is implemented, the steps should include these checks in the test copy.

| Terminal command | What should happen |
| --- | --- |
| `python3 greet.py --help` | Instructions explain the name argument |
| `python3 greet.py Mina` | The screen shows `Hello, Mina!` |
| `python3 greet.py "   "` | The screen shows `Enter a name.` and the program reports failure |
| `python3 greet.py Mina` | The greeting works again |

The program is an exercise you ask Codex to build. It isn't bundled with this template. If the test copy uses a different startup command, follow the verified guide and check that it still meets your brief.

Only the designated tester should respond in the agreed channel. Copy **one complete line** from the filled test guide. Keep the full ID and the scope, such as `S-01` or `release`. For `CHANGES` or `REJECT`, replace the description with the actual problem.

- **APPROVE** means you tried the listed behavior and accept that exact version.
- **CHANGES** asks for a correction. Give the failing step, expected result and actual result.
- **REJECT** identifies a blocker that prevents acceptance.

An integrated release always needs its own decision, even after all slices passed. Acceptance never pushes code or deploys a service. Keep the verified startup guide, tests and [private records](../SECURITY.md) together.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| Python command missing or opens a store | Install Python 3, reopen VS Code and retry the version check. Try `python --version`. On macOS and Linux, use `python3`. |
| `can't open file` or `No such file` | In **File → Open Folder**, pick the inner directory with `AGENTS.md` and `tools`. Close the old terminal and open a new one. |
| `HOLD / Unfilled product overview` | Expected on the unused template. Use the example command in step 3 or replace the entire questionnaire in step 5. |
| Missing `docs/plan.md` or a sample marker | Save the brief, run the planning prompt and ask Codex to finish the real plan. Renaming a sample file alone is insufficient. |
| `REVIEW` or unanchored text | Compare the cited lines with the approved brief. Ask the planner to map each obligation or explain genuine context. |
| `WAITING FOR`, `PENDING` or a successful status command with blocked work | Read the named dependency, remote job or human checkpoint. The command can succeed while work remains blocked. |
| Skill check says `FALLBACK` | Re-extract a clean copy. Compare the named skill and its policy with the supplied files. Don't change digests just to pass. |
| Missing role, model or permission | Check [routing](using-codex.md#choose-models), workspace trust and the selected folder. Restart chat after changes. Never bypass a required review. |
| `RECHECK_REQUIRED` or a changed candidate | Stop editing the test copy. Ask Codex to reconcile changes, rerun checks and prepare a new guide. Keep the previous evidence. |
| Interrupted work, missing journal or unsupported hard links | Stop writers. Preserve all files. Use [recovery instructions](existing-project.md#resume-or-recover) on a private copy. |
| Optional Graphify exits with 5 | Continue by inspecting source, changes and tests directly. No Graphify installation is needed for the example. |

If you need help, share the version, operating system, Python version, exact command and **redacted** error. Never attach a real project, journal, private brief or login details to an issue.
