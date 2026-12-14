# ai-dev CLI

Requires Python 3.10 or newer; no downloaded Python dependencies.
Run the executable `ai-dev` from a pinned checkout. The CLI does not create
Git branches, execute provider agents or ask for credentials. Only `fetch` uses
the network.

```sh
./ai-dev fetch 2.1.0 --source https://github.com/OWNER/REPOSITORY
./ai-dev init --root /path/to/project --version 2.1.0 --source https://github.com/OWNER/REPOSITORY
./ai-dev migrate --root /path/to/legacy-project --version 2.1.0 --source URL --dry-run
./ai-dev adapter add github-copilot --root /path/to/project
./ai-dev check --root /path/to/project
./ai-dev command test --root /path/to/project
./ai-dev upgrade --root /path/to/project --dry-run
./ai-dev upgrade --root /path/to/project --to 2.2.0
./ai-dev rollback --root /path/to/project
```

The contract of the configuration and lock files is in `docs/v2/e15-contracts.md`.

## Native workflows

`init` also writes the project hooks in `.claude/settings.json`. The CLI manages only the hook entries
whose command starts with `ai-dev hook `; other settings stay yours. The hooks need `ai-dev`, Git and a
POSIX shell (Git Bash on Windows) on `PATH`; `ai-dev doctor` reports them.

In the project, declare the commands and the test data in `.ai-dev/config.json`:

```json
{"commands": {"test": {"argv": ["python", "-m", "unittest"]}}, "testing": {"data": "synthetic"}}
```

Set `testing.data` to `synthetic` or `disposable` only when the tests cannot reach production data or
services. Without it, `ai-dev flow verify` refuses to run. Optional keys: `models` (per role), `limits`
and `extensions`. Apply a change with `ai-dev upgrade`.

```sh
ai-dev spec new greeting --reduced
ai-dev spec check 001-greeting
ai-dev spec digest 001-greeting
ai-dev flow status
```

Only you approve a specification, with the `/v2-approve` line. One exception: a `/v2-task` request that states
every scope path, requirement and acceptance criterion of the reduced specification word for word is the
approval.

The run state is in `.ai-dev-state/`, which Git ignores. Approvals are in `<home>/approvals/`, outside
the project.

What the hooks enforce, and what they do not:

- Enforced during an active run, for the main session and subagents: the write paths per role and phase,
  a short allow list of `ai-dev`, `git` and `gh` commands, and the gates of `ai-dev flow next`.
- Credential files, enforced during an active run: the hooks identify a credential file by its name only
  (for example `.env`, `.env.local`, `*.pem`, `secrets.json`). They refuse:
  - a read that names a credential file, or a path that resolves to one through a link;
  - a Grep whose folder holds a credential file that its `glob` or `type` does not leave out. The refusal
    prints an exclusion glob, for example `!{.env,secrets.json}`, that the hook accepts. A Grep outside the
    project, or over a folder that holds more than 20,000 entries, is refused;
  - patch output of `git show`, `git diff` and `git log -p` when Git tracks a credential file or a commit
    of a branch, tag or reflog added one. Add `--stat` or `--name-only`, or end the command with paths
    that leave the file out (the refusal prints `-- . ':(exclude)<path>'`). `gh pr diff` needs
    `--name-only`.
- Credential files, not covered: tool calls outside an active run; a credential file with another name;
  the output of the project commands that `ai-dev flow verify` runs; Git objects that no branch, tag or
  reflog reaches; `gh api` responses, which can hold pull request patches. Keep credentials out of the
  project.
- Optional, applied by a person: Claude Code `permissions.deny` rules in `.claude/settings.json` also
  apply outside a run. The CLI does not write them, and keeps them when it updates the file. Example:
  `"permissions": {"deny": ["Read(./.env)", "Read(./.env.*)", "Read(./**/secrets.json)"]}`. Check in the
  Claude Code version in use that each pattern refuses Read, Grep and Glob as expected.
- Behavioural only: skill and role instructions, and the order of work inside a phase.
- Not a security boundary: the hooks do not isolate the operating system. A person or a process outside
  the harness can change files. `bypassPermissions` mode is not supported and was not validated.
- A role cannot run other programs during a run. Run project tools, code generators and extension
  scripts outside a run.

Migration installs v2 alongside v1. It does not convert in-progress v1 state
or remove legacy assets. Existing project guidance remains yours. If absent,
the CLI creates a project-owned AGENTS.md that rollback deliberately retains.
The manifest tracks generated files by digest. Upgrade or rollback rejects
unmanaged collisions and local drift rather than overwriting those changes.
Rollback reverses the last successful install or update, not arbitrary Git
history. Dry runs make no directories or files.

Digests of managed text ignore the difference between CRLF and LF, so a
checkout with `core.autocrlf` is not drift. Content with a NUL byte or invalid
UTF-8 is compared byte for byte. The CLI refuses symbolic links and Windows
junctions below the project root, and as the root itself.

An interrupted transaction refuses subsequent writes. Before recovery, back up
the project and inspect the journal with the maintainer. The serialized
before-images are only for the listed managed paths. Verify that there is no
running writer before repairing those paths and clearing a stale journal or
lock. The CLI expects a trusted workspace with no concurrent external writer.
Treat printed `doctor` CLI presence as discovery, not native runtime validation.

## Version cache

Needs Git. List the allowed sources in `<home>/sources.json` as
`{"sources": ["https://..."]}`. `<home>` is `AI_DEV_HOME` or `~/.ai-dev`. A
release is the tag `v<version>` whose `core/manifest.json` names that version.
First use shows the commit and content digest and requires the full commit at a
terminal. Without a terminal, a version with no pin is refused. A terminal check
does not prove that a person answered. A pin that the user writes into
`<home>/trust.json` before the first use is the stronger path. Later calls for a
cached version are offline and verify the content.

`init`, `check`, `adapter add`, `rollback` and `upgrade` without `--to` never use
the network. Only `fetch` and `upgrade --to` do.
