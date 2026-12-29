# Contributing

Please read our [code of conduct](CODE_OF_CONDUCT.md) before participating. Use a fresh copy of the workflow repository. Keep private projects, generated evidence, agent conversations and account settings elsewhere. For a security concern, follow [private reporting](SECURITY.md).

## Report a problem

Check [troubleshooting](docs/getting-started.md#troubleshooting) first. Include the release, operating system, Python version, relevant editor version, steps to reproduce with invented data, expected behavior and actual output. A small example is easier to reproduce than a whole project.

## Run the offline tests

Use Python 3.12 or 3.13 from the repository root. No dependency installation or account is needed.

**Windows**

```powershell
py -3 -B tools/codex_workflow/verify_install.py --full
```

**macOS or Linux**

```sh
python3 -B tools/codex_workflow/verify_install.py --full
```

The full check validates the configuration and examples, then runs all nine offline suites in one process. Version 6.4.1 contains 201 tests. Expect `OK` and `Local checks passed.` The optional live Graphify test is excluded. A skipped offline test makes the command exit unsuccessfully. If the filesystem blocks symbolic or hard links, use a suitable test volume or the Linux checks in Actions. Keep the original error in the report.

To focus on one suite, use a command such as `python3 -B tools/codex_workflow/reliability_tests.py -v`. For Graphify use `python3 -B tools/codex_workflow/graph_selftest.py Offline`. Tests use synthetic fixtures in temporary directories. Never copy fixture evidence into a real project.

## Send a change

1. Create a branch in your fork. Keep the change focused. Include a regression test for any behavior change.
2. Update the related user instructions, templates and checks together. Keep role names, existing record formats and example data consistent. Document migration steps if an old project would need them.
3. For bundled skill changes, review [provenance and maintenance](docs/workflow/ecc-reference.md#provenance-and-maintenance) before adjusting the lock. Keep the original credit and license.
4. Run the full offline check. Run `git diff --check` and review `git status --short`, including new files. Remove private material before staging.
5. Open a pull request. Describe the problem, the solution, commands and results, and anything you couldn't verify. Use synthetic examples. Keep independent review and human decisions intact.

## Maintainer release checks

Use a clean checkout. Confirm that the two Linux jobs in [Workflow checks](.github/workflows/checks.yml) pass on the intended commit. Check the README on a fresh extraction including dotfiles. Review the staged files, credits, license, version and release notes. Check named roles in a trusted local editor session before claiming live compatibility. Publish only the reviewed commit and matching artifacts. Verify the downloadable ZIP in a separate folder. Keep private vulnerability reporting available.

After publishing, open **Insights → Community Standards** to verify that GitHub recognizes the code of conduct. Click the README badges to check that the first opens this project’s **Workflow checks** runs and the second opens the MIT license.

If you reuse this repository as a template, update both GitHub URLs in the status badge to match your own owner, repository, workflow filename and branch. Remove the badge if you do not run those checks. Keep the license badge consistent with the license of your project.
