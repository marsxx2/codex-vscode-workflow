# Add the workflow to an existing project

Try the [offline example](getting-started.md#3-check-your-installation) on a fresh extraction first. The workflow reads specific paths. Dropping the whole ZIP into a subfolder will leave it disconnected from your project.

## Make a working copy

1. Pause active editors, agents and jobs that write files. Make a private backup of the **entire** project. Include hidden files, Git metadata, uncommitted and ignored work, local data and any existing records. Check you can open and restore the backup. A Git branch alone will miss untracked files.
2. Extract the template **beside** the project. Make a separate copy of your project for the merge. Keep the backup untouched.
3. Open the project copy in VS Code. Check which folder owns the application, instructions and CI. If another workflow is already installed, read [Resume or recover](#resume-or-recover) first.
4. Compare files with the same name. In VS Code, right-click one file and choose **Select for Compare**, then right-click the other and choose **Compare with Selected**. Copy missing files. Merge overlapping files line by line or ask the project owner for help.

## What to bring over

| Template path | How to handle it |
| --- | --- |
| `AGENTS.md` | Merge the workflow instructions with local rules. Check nested instructions and overrides. Preserve stricter restrictions. |
| `.codex/config.toml`, `.codex/agents/` | Check access, model choices and existing names. Keep all nine role definitions. Resolve name conflicts explicitly. |
| `.agents/skills/ecc-*/` | Keep the six folders and supplied lock together. Avoid overwriting a different skill with the same name. |
| `tools/codex_workflow/` | Copy as one set, including Python modules, policies, examples, tests and manuals. |
| `docs/` | Bring in the templates, workflow guides and missing catalogs. Preserve any populated brief, plan, decisions, contracts and evidence. Review files with identical names. |
| `.gitignore`, `.graphifyignore`, `.graphifyrc` | Merge private paths and local cache rules. Keep existing exclusions. Check for overlap with application files. |
| `.vscode/extensions.json`, `.gitattributes` | Optional. Merge the recommendation if useful. Preserve the project's line-ending policy and the reviewed template files. |
| `LICENSE`, `THIRD-PARTY-NOTICES.md` | Retain both notices with the copied material. If the project has its own license, keep that file and place the workflow license in a clearly named file such as `LICENSE-codex-workflow`. |

Keep your existing product README, license, contribution rules, issue forms, CI jobs and security policy. The template's root README and `.github/` are for maintaining this distribution. Do not install its CI over your product jobs. Update documentation links to match your layout, including notice paths if renamed.

The project checker reserves [specific folders and filenames](../tools/codex_workflow/README.md#3-freeze-actual-inputs), including `docs/state`, `docs/reports` and `.workflow-inputs`. If your application uses them for product files, stop and resolve the overlap before relying on a snapshot. Ignored evidence needs its own versioned, private backup.

## Verify the merge

Run the [installation checks](getting-started.md#3-check-your-installation) in the merged copy. Review the diff against the original project. Rerun the project's normal tests. Keep the integration separate until you can account for all changes.

Fill or confirm `docs/product-overview.md`. Include actual startup steps, constraints, permissions, required CI jobs and approved testers. Open a new Codex chat and start with a read-only assessment.

```text
Read the existing project, its instructions, current changes and brief.
Identify conflicts with this workflow, required CI and the smallest safe next
step. Preserve all work. Report in chat only. No edits, builds or indexing.
```

Resolve any conflicts, then use a [planning prompt](using-codex.md#plan-without-building). For an established project, reuse valid setup. Review the plan before authorizing one specific slice.

## Resume or recover

- **Existing workflow.** Keep existing `docs/recovery.md`, `docs/retained.txt`, `docs/state/`, proofs, frozen inputs, guides, human messages and history together. Never initialize a second journal over these records. Earlier private versions may need format-specific migration. Use the corresponding original migration instructions and a staging copy.
- **Already on 6.4.** The 6.4.1 checker retains the v64 record format. For the checker fix, compare `check.py`, `ledger.py` and `lifecycle.py` with your installation and merge them together. Add `reliability_tests.py` and run the full suite in a clean release copy. Never run `dispatch.py migrate` again on an initialized journal. Reconcile conflicting completed CI results and missing writer evidence before relying on older approvals.
- **Interrupted build.** Confirm each worker's status and inspect partial changes. Run `python3 -B tools/codex_workflow/dispatch.py inspect` and `python3 -B tools/codex_workflow/check.py status` from the project root. On Windows use `py -3` for `python3`. Follow [interrupted journal recovery](../tools/codex_workflow/protocol.md#interrupted-journal-recovery) if needed. Never invent a stop record or erase a failure.
- **Filesystem errors.** Record publication uses hard links. Use a local filesystem that supports them. Preserve everything, copy to a supported private volume, compare the files and rerun checks before continuing. Avoid editing a synchronized or moving test copy.
- **Rollback.** Pause writers. Preserve the attempted merge and any later work separately. Restore the verified backup into a separate folder. Compare changes and reconcile anything newer, including private records. Never discard a later human decision or overwrite uncommitted work.
