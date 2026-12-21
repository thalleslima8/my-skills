# ai-dev CLI

Requires Python 3.10 or newer; no downloaded Python dependencies.
Run the executable `ai-dev` from a pinned checkout, or install the package of a
release tag. The CLI does not execute provider agents or ask for credentials.
`ai-dev flow branch` creates the `flow/<date>` branch of a run. The network is
used by `fetch`, `upgrade --to`, `flow ci` and `flow rerun`; the last two call
`gh`.

This page is the technical reference. For a guided path, read
[Getting started](../docs/getting-started.md).

```sh
SOURCE=https://github.com/thalleslima8/my-skills
ai-dev fetch 2.0.1 --source $SOURCE
ai-dev init --root /path/to/project --version 2.0.1 --source $SOURCE
ai-dev migrate --root /path/to/legacy-project --version 2.0.1 --source $SOURCE --dry-run
ai-dev adapter add github-copilot --root /path/to/project
ai-dev check --root /path/to/project
ai-dev doctor --root /path/to/project
ai-dev command test --root /path/to/project
ai-dev upgrade --root /path/to/project --dry-run
ai-dev upgrade --root /path/to/project --to 2.0.1
ai-dev rollback --root /path/to/project
```

`--source` takes the plain `https` URL that `sources.json` lists. `command` prints
the configured argument list and does not run it. The contract of the
configuration and lock files is in [E15 contracts](../docs/v2/e15-contracts.md).

## Workflow and specification commands

The workflows call these commands from the project root.

| Command | Effect |
|---|---|
| `ai-dev spec new <name> --full\|--reduced` | Create `specs/<id>/` (default: reduced) |
| `ai-dev spec check <id>` | Check the structure of a specification |
| `ai-dev spec digest <id>` | Print the digest that an approval names |
| `ai-dev flow status` / `next` | Show the run, or end the current phase |
| `ai-dev flow diff` / `verify` / `usage` | Show changed files, run project commands, report tokens |
| `ai-dev flow attach <id>` / `select <role> <reason>` | Attach a specification, or select a conditional role |
| `ai-dev flow round mediation` / `compare <file>` / `reassess` | Record mediation |
| `ai-dev flow diagnose <yes\|no> <evidence>` / `triage <file>` | Record a diagnosis or a comment triage |
| `ai-dev flow classify <new\|A\|B\|C> <note>` | Classify a failed verification |
| `ai-dev flow fix <review\|ci\|polish>` / `block <reason>` | Start a correction round, or record a blocker |
| `ai-dev flow branch` / `deliver` / `ci` / `rerun` | Deliver the run |
| `ai-dev flow abort` | End the run. A person runs it in a terminal |

`ai-dev hook <event>` is the entry of the harness hooks. Do not call it yourself.
`ai-dev run <workflow> --simulate <file>` or `--dry-run` is a development tool; it
starts no model session.

## Upgrade from 2.0.0

These steps need the published tag `v2.0.1`.

1. Install the `ai-dev` of 2.0.1. An `ai-dev` 2.0.0 does not know the new hook events.
2. In the project, run `ai-dev upgrade --to 2.0.1 --dry-run`, then `ai-dev upgrade --to 2.0.1`.
3. Run `ai-dev doctor` and `ai-dev check`, then commit the changed files.
4. In an open run, launch each role again: a role result of 2.0.0 does not satisfy a gate.
5. In an open specification run that is past mediation, run `ai-dev flow reassess`.

`ai-dev rollback` returns the project files to the previous version. It does not change the run state in
`.ai-dev-state/`. An `ai-dev` 2.0.0 cannot read a run state that 2.0.1 wrote: it reports
`$: unexpected field` and its hooks block. `/v2-stop abort` does not change this. After the rollback, move
`.ai-dev-state/session.json` out of that folder, keep the copy as the record of the run, and start a new
run. Approvals stay, because they are outside the project.

## Native workflows

`init` also writes the project hooks in `.claude/settings.json`. The CLI manages only the hook entries
whose command starts with `ai-dev hook `; other settings stay yours. The hooks need `ai-dev`, Git and a
POSIX shell (Git Bash on Windows) on `PATH`; `ai-dev doctor` reports them, and it names the project hooks that differ from the pinned release.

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

### Role reports

A role result counts only after the harness shows that the report reached its caller:

- Claude Code `auto` mode: the role reports through `SubagentHandback`. The launch result (foreground) or
  the delivery record in the session transcript (background) confirms it.
- `default`, `acceptEdits`, `dontAsk` and `plan` modes: the final message of the role is the report.
- Another mode: no report counts.

`ai-dev flow status` names each result that is pending or did not count. Launch the role again to replace it.
A report that the harness flags or withholds does not count. The transcript format is not a stable
interface of Claude Code: after a harness update that changes it, background reports stay pending.

In `/v2-spec`, create or attach the specification before you launch a role, and record the comparison with
`ai-dev flow compare specs/<id>/mediation.json` before drafting. `ai-dev flow reassess` returns a specification
run to a new assessment, for example a run that 2.0.0 started. It keeps the draft, the
counters and the approvals.

A `/v2-` command that follows blank lines or sits in pasted text does not run. A hint says so; type the
command at the beginning of an empty prompt, select it, then paste only the arguments.

What the hooks enforce, and what they do not:

- Enforced during an active run, for the main session and subagents: the write paths per role and phase,
  a short allow list of `ai-dev`, `git` and `gh` commands, and the gates of `ai-dev flow next`.
- Credential files, enforced during an active run: the hooks identify a credential file by its name only
  (for example `.env`, `.env.local`, `*.pem`, `secrets.json`). They refuse:
  - a read that names a credential file, or a path that resolves to one through a link;
  - a Grep whose folder holds a credential file that its `glob` or `type` does not leave out. The refusal
    prints an exclusion glob, for example `!{.env,secrets.json}`, that the hook accepts. A Grep outside the
    project, or over a folder that holds more than 20,000 entries, is refused;
  - Git output that can print a credential file that Git tracks or that a commit of a branch, tag or
    reflog added: the patch of `git show`, `git diff` and `git log -p`, the lines of `--check`, and
    `git status -v`. Add `--stat` or `--name-only`, or end the command with paths that leave the file
    out (the refusal prints `-- . ':(exclude)<path>'`). While such a file is known, patch output takes
    only commits, ranges of commits and paths after `--`: a `rev:path`, a tree, a blob, a tag of a tree
    or a blob, `git log --all` and a path before `--` are refused. The hook reads an option value as Git
    does: in `--since --name-only`, `--name-only` is the date;
  - `git show` or `git diff` of a file named by an object ID or a tag, and `git show --all`;
  - `gh pr diff` in a form other than `gh pr diff --name-only` or `gh pr diff <number> --name-only`, and
    a `gh` flag with a value, for example `--name-only=false` or `--draft=false`;
  - every `gh api` call outside an allow list. REST: `GET` of `repos/{owner}/{repo}/pulls/<n>`, its
    `reviews` and `comments`, and `repos/{owner}/{repo}/issues/<n>/comments`, with the paging fields
    `per_page` and `page` only and a JSON Accept header only. GraphQL: a document whose names outside
    strings are in the review-thread allow list (`guard.GRAPHQL_NAMES`), so the text of a reply is free.
    Review comment diff hunks (REST review `comments`, GraphQL `diffHunk`) are refused while Git tracks
    or once tracked a credential file.
- Credential files, not covered: tool calls outside an active run; a credential file with another name;
  the output of the project commands that `ai-dev flow verify` runs; Git objects that no branch, tag or
  reflog reaches; other `gh` output, for example CI logs (`gh run view --log`) and the text that a person
  wrote in a pull request comment or review. Keep credentials out of the project.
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

## When a v2 command does not start a run

If `/v2-spec` produces a normal reply and `ai-dev flow status` shows `"run": null`, stop before writing the specification. Claude Code can treat a pasted command as ordinary text.

1. Start on the first line of an empty prompt. Type `/v2-spec`, select it, then paste only the arguments after a space.
2. Check `ai-dev flow status` again. If no run started, run `ai-dev check` and verify that Claude Code loaded the project's `UserPromptExpansion` hook. Do not invoke the hook manually.

A hint prints when the prompt holds an unexpanded `/v2-` command. Its check in the VS Code text box is open: see [issue #3](https://github.com/thalleslima8/my-skills/issues/3).
