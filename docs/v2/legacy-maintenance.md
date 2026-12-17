# Legacy surface maintenance

`evals/baseline/legacy-lock.json` records a digest for each file under
`plugins/`, `.claude-plugin/` and `scripts/usage-report.ps1`. Its
`baseline_commit` preserves the migration baseline and does not change.
CI fails when a file is added, removed or modified without a lock update.
Line endings alone do not count.

To make an approved maintenance change:

1. Get the maintainer's approval for the change.
2. Edit the legacy files.
3. Run `python scripts/legacy_guard.py approve --reason "<why>" --approved-by "<maintainer>"`.
4. Commit the files and the lock together. The reviewer checks the new
   `approvals` entry and the changed digests.

Agents must not run `approve` without that approval. The script does not
authenticate the approver: the control is the human review of the lock diff.
Branch protection is a repository setting and is not configured by this file.
