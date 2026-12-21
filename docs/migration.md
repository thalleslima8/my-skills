# Migration

## From v1 to v2

v2 adds files next to v1. It removes no v1 file and converts no v1 run. You can keep both.

Two different tools use the word "migrate":

| | `migrate-legacy-claude` | `ai-dev migrate` |
|---|---|---|
| What it is | A skill of the v1 `workflow` plugin | A command of the v2 CLI |
| Purpose | Move local v1 commands to the v1 plugin | Add v2 files to a project |
| Removes files | Replaced local commands, after a backup and your confirmation | None |

Neither tool needs the other. The first one is described in the
[v1 documentation](legacy/README.md#adopting-in-an-existing-project).

### Steps

1. Finish each active v1 run with v1.
2. Commit your work.
3. Install the CLI and fetch the release. See [Getting started](getting-started.md).
4. Preview, then migrate:

   ```bash
   ai-dev migrate --version 2.0.1 --source https://github.com/thalleslima8/my-skills --dry-run
   ai-dev migrate --version 2.0.1 --source https://github.com/thalleslima8/my-skills
   ai-dev check
   ```

5. If the command created `AGENTS.md` and your rules are in `CLAUDE.md`, add the line `@AGENTS.md` to
   `CLAUDE.md`, on its own line.
6. Set the commands and `testing` in [Configuration](configuration.md), then run `ai-dev upgrade`.
7. Read `git status --short`, then commit the files by name. See
   [Getting started](getting-started.md#configure-the-project).

`ai-dev` refuses to overwrite a file that it does not manage. `ai-dev rollback` undoes the migration. It
keeps the `AGENTS.md` that it created, and an empty `.ai-dev/` folder can stay.

## From 2.0.0 to 2.0.1

1. Install the `ai-dev` of 2.0.1. The `ai-dev` of 2.0.0 does not know the new hook events.
2. Fetch 2.0.1.
3. Run `ai-dev upgrade --to 2.0.1 --dry-run`, then `ai-dev upgrade --to 2.0.1`.
4. Run `ai-dev doctor` and `ai-dev check`. Commit the changed files.
5. In an open run, launch each role again. A role result of 2.0.0 does not satisfy a gate.
6. In an open specification run that is past mediation, run `ai-dev flow reassess`.

### Return to 2.0.0

`ai-dev rollback` restores the project files. It does not restore the run state. The `ai-dev` of 2.0.0
cannot read a run state that 2.0.1 wrote. It reports `$: unexpected field`, and its hooks block.
`/v2-stop abort` does not help. Move `.ai-dev-state/session.json` out of the folder, keep the copy as the
record of the run, and start a new run. Approvals stay.

The `ai-dev check` of 2.0.0 reports `ok` on an upgraded project. It does not say that the tool is too old.

## From the validation pre-release 2.0.0-rc.1

`v2.0.0` has the same code as `v2.0.0-rc.1`. Move to the latest release with
`ai-dev upgrade --to <version>`.
