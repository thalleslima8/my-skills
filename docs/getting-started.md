# Getting started

This guide installs a pinned release and initializes a project. The examples use release 2.0.1 and a
Bash shell. On Windows, use Git Bash.

## Prerequisites

- Git, and Python 3.10 or newer.
- Claude Code.
- `bash` on `PATH`.
- `gh`, signed in, if you want pull requests and CI results.

## Install the CLI

```bash
python -m venv ~/.venvs/ai-dev
source ~/.venvs/ai-dev/bin/activate        # Git Bash on Windows: ~/.venvs/ai-dev/Scripts/activate
pip install "git+https://github.com/thalleslima8/my-skills@v2.0.1"
ai-dev --help
```

The hooks call `ai-dev` by name. Start Claude Code from a shell where `ai-dev` is on `PATH`.
You can also run the executable `ai-dev` from a checkout of the tag, but the hooks still need it on `PATH`.

## Fetch and trust a release

`ai-dev` keeps its data in `~/.ai-dev`. The variable `AI_DEV_HOME` selects another folder.

1. Write the permitted source into `~/.ai-dev/sources.json`:

   ```json
   {"sources": ["https://github.com/thalleslima8/my-skills"]}
   ```

2. Fetch the release in an interactive terminal:

   ```bash
   ai-dev fetch 2.0.1 --source https://github.com/thalleslima8/my-skills
   ```

3. Compare the commit and the content digest with the values below. Then type the full commit.

| Release | Commit | Content SHA-256 |
|---|---|---|
| 2.0.1 | `e2f23a6de22dcd133db0ffe60458daa290b74951` | `d23ca5fd4cee6d96e4ba8f09cee90a9f68ffa816a0a90fbcb2bfe7f6f5e71e83` |

Without a terminal, `fetch` refuses a release that has no pin. You can write the pin into
`~/.ai-dev/trust.json` before the first use:

```json
{"https://github.com/thalleslima8/my-skills 2.0.1": {
  "commit": "e2f23a6de22dcd133db0ffe60458daa290b74951",
  "content_sha256": "d23ca5fd4cee6d96e4ba8f09cee90a9f68ffa816a0a90fbcb2bfe7f6f5e71e83"}}
```

## Initialize a new project

```bash
cd /path/to/project
ai-dev init --version 2.0.1 --source https://github.com/thalleslima8/my-skills --dry-run
ai-dev init --version 2.0.1 --source https://github.com/thalleslima8/my-skills
```

The dry run writes nothing. The real run writes:

- `.ai-dev/config.json` and `.ai-dev/lock.json`.
- `.claude/agents/v2-*.md` and `.claude/skills/v2-*/`.
- The `ai-dev hook` entries in `.claude/settings.json`. Your other settings stay.
- `AGENTS.md`, only when the project has none.

Add the adapter for GitHub Copilot only if you need its read-only profiles:

```bash
ai-dev adapter add github-copilot
```

For an existing v1 project, read [Migration](migration.md).

## Configure the project

Edit `.ai-dev/config.json`. Keep all the generated keys. Change `commands.test` and add `testing`:

```json
"commands": {"build": null, "lint": null, "start": null,
             "test": {"argv": ["python", "-m", "unittest", "discover", "-s", "tests"]}},
"testing": {"data": "synthetic"}
```

Replace the argument list with the test command of your project. Then run:

```bash
ai-dev upgrade
ai-dev command test
ai-dev check
ai-dev doctor
```

`ai-dev command test` prints the configured command. It does not run it. See
[Configuration](configuration.md).

Then commit the generated files. A run needs a Git revision. Read the status first, and stage named files:

```bash
git status --short
git add AGENTS.md .ai-dev/config.json .ai-dev/lock.json .claude/settings.json .claude/agents/v2-* .claude/skills/v2-*
git commit -m "chore: add my-skills v2"
```

With the Copilot adapter, also stage `.github/agents/v2-*`. Do not stage `.ai-dev/rollback.json`: it is the
local undo record of the CLI.

Set the default branch of the remote, so that the run can protect it:

```bash
git remote set-head origin -a
```

## Add another developer

The generated files are in Git, but the CLI and the release cache are not. Each developer does these steps
once: install the CLI, write `sources.json`, and fetch the version in `.ai-dev/lock.json`. Then run
`ai-dev check`.

## Upgrade and roll back

A project never upgrades by itself. To move to another release:

1. Install the `ai-dev` of that release.
2. Fetch the release, as above.
3. Preview the change, then apply it:

   ```bash
   ai-dev upgrade --to 2.0.1 --dry-run
   ai-dev upgrade --to 2.0.1
   ai-dev check
   ```

4. Read `git status --short`, then stage and commit the changed files by name, as above. Include the files
   that the upgrade removed.

The dry run needs the release in the cache.

To return to the previous state:

```bash
ai-dev rollback --dry-run
ai-dev rollback
```

`rollback` reverses only the last successful write of the CLI. It refuses when you edited a managed file.
It does not change the run state in `.ai-dev-state/`. To go back from 2.0.1 to 2.0.0, read
[Migration](migration.md#from-200-to-201).

## Next step

Read [Workflows](workflows.md), or follow the [end-to-end feature](examples/end-to-end-feature.md).
