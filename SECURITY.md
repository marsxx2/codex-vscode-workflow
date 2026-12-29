# Security and privacy

## Report a vulnerability privately

For the current public version, open this repository on GitHub and choose **Security and quality → Report a vulnerability** if available. On older layouts, look under **Security → Advisories**. See [GitHub's private reporting instructions](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately).

Include the version, environment, impact and smallest safe reproduction using invented data. If private reporting is unavailable, ask a maintainer to enable it without disclosing the issue. Keep sensitive details out of public issues, pull requests and screenshots. Never include access tokens or private project files.

## Before using the workflow

- Review the project files and extensions before granting trust. Use a separate project folder with only the inputs you intend to share. Keep organization and system restrictions in effect.
- The quick check and bundled examples run locally. Codex chat and agent work can send project context to your configured service. Check your account and organization settings before supplying sensitive information.
- The local checker reads records. Other tools can write journals and proofs, execute tests or invoke an optional local Graphify binary. Review commands and run trusted code only. Agent instructions alone do not enforce operating system permissions.
- Protect source copies, test logs, user replies and screenshots. Use synthetic data. Avoid entering secrets in project configuration, the brief or chat.

## Keep project data separate

Use a fresh copy for the public template. The example `docs/product-overview.md` is **tracked**. Filling it changes a file Git can publish. Plans, design files and other project content may also be included in commits. Review staged files and changes before sharing.

The supplied `.gitignore` excludes local working records such as `docs/state/`, `docs/proofs/`, `docs/reports/`, `docs/history/`, `docs/human-tests/`, `docs/candidates/`, `docs/progress.md`, `docs/recovery.md`, `docs/retained.txt` and `.workflow-inputs/`. These records are essential for resuming work. Keep a private, versioned backup with the original messages and evidence. Verify that you can restore it.

Ignore rules do not protect files already tracked, prevent reading by tools, or filter a ZIP created by a file manager. Check your actual Git history and export contents. Never upload an active project as the template. If you discover exposed credentials, revoke or rotate them with the provider and follow your incident response process.

A successful check verifies local consistency. It cannot prove who sent a message, whether a remote job ran, whether a reviewer was independent or whether a program is safe to deploy.
