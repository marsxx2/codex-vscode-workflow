# Release notes

## v6.4.1 · First public release

Codex Workflow for VS Code turns a project brief into a reviewable plan, assigns implementation and testing to separate roles, and records the version a human accepted.

### Included

- Nine project roles coordinated in groups of up to three open child threads.
- Planning and acceptance templates for single applications, multiple clients, modular monoliths and distributed services.
- Local Python tools for checking plans, tracking work, recording evidence and resuming interrupted builds.
- Two offline examples, six adapted ECC skills and optional local Graphify support.
- A single installation check and an offline regression suite covering 201 tests.

### Reliability

The checker reconciles completed CI results with retained records. It also compares recorded assignments with actual changes to frozen files. Contradictory results and missing contributions hold the affected work. The checker preserves the v64 record format.

### Getting started

Extract the ZIP, open the folder containing `AGENTS.md` in VS Code and follow the README. Python 3.12 or 3.13 is recommended. The example checks require no account. Live use requires Codex access, supported model settings and the named roles.

Offline results cover the local tools. A live IDE session, an external Graphify installation, remote product checks and final human acceptance each need separate verification. The workflow does not publish or deploy a product.
