# E15 contract: project configuration, lockfile and versions

Status: **IMPLEMENTED in this branch.** Schemas: `core/schemas/project-config.json`
and `core/schemas/project-lock.json`. Examples: `docs/v2/examples/`. Tests:
`tests/v2/test_project.py`, `test_distribution.py`, `test_cli.py`.
The starter template ships neither file. `ai-dev init` creates the configuration.

## Files in a project

| File | Owner | Content |
|---|---|---|
| `.ai-dev/config.json` | project | What the project asks for: release, adapters, stack, commands, workflow, quality, approvals, extensions |
| `.ai-dev/lock.json` | CLI | What the CLI resolved: commit, content digest, adapter versions, managed file digests |

Both files are committed. `config.json` is the only source of executable
commands. `AGENTS.md` describes conventions and points to the configuration.
`upgrade` makes the lock follow the configuration.

## Commands

| Command | Network | Effect |
|---|---|---|
| `ai-dev fetch V --source URL` | yes | Download release `V` into the user cache and record a trusted pin |
| `ai-dev init --version V --source URL [--adapter A]` | no | Needs a cached, trusted `V`. Writes config, lock and assets. Every command starts as `null` |
| `ai-dev migrate --version V --source URL` | no | Same as `init` for a project with legacy assets |
| `ai-dev check` | no | Verifies cache, pin, lock, config and managed files |
| `ai-dev upgrade` | no | Applies the configuration to the lock |
| `ai-dev upgrade --to V [--source URL]` | yes, not with `--dry-run` | Moves to release `V`. A dry run needs `V` in the cache |
| `ai-dev adapter add A` | no | Adds an adapter to the configuration and the lock |
| `ai-dev rollback` | no | Undoes the last write from the stored record |
| `ai-dev command build\|test\|lint\|start` | no | Prints the structured command or fails with a message |
| `ai-dev doctor` | no | Reports Python, Git, Docker, clients, cache and an interrupted write |

`--dry-run` makes no file and no directory. Every write is one transaction with
a recovery record.

## Rules

1. `framework.version` is an exact version. Ranges are not accepted. The source
   is `https` without credentials and must be in the user allow list
   (`<home>/sources.json`). A project file cannot add a source.
2. A release is the Git tag `v<version>`. Identity is the commit and the content
   digest, not the tag. The digest covers every file under `ai-dev`, `adapters/`,
   `cli/` and `core/` (so also scripts, schemas and templates), over Git blob
   bytes. Links, submodules, unsafe names and case collisions are refused.
3. First use of a release needs a person to type the full commit at a terminal,
   or a pin that the user wrote into `<home>/trust.json` before. A terminal does
   not prove that a person answered. Without either, the CLI refuses.
4. The CLI verifies the cache digest before it loads the renderer from it. The
   cache is per user, keyed by digest and never changed in place. Two projects
   can use two versions at the same time.
5. A command is `null` (not defined) or `{argv, cwd?, timeout_seconds?}`.
   `argv` is a list. The CLI starts no shell and refuses an argv that names one.
   `ai-dev command X` fails with an actionable message while `X` is `null`.
   `init` succeeds with every command `null`.
6. The configuration can tighten policy and never relax it: `quality` accepts
   only `true`, `true` and at most 2 fix rounds. `approvals` can add operations
   to `require_human` and `extra_deny` and has no way to remove a denial.
   `workflow.autonomy` has no unattended value.
7. `extensions` names optional skills in `core/extensions/`. An unknown name is
   refused.
8. A format 1 manifest (`.ai-dev/manifest.json`) names no commit. `upgrade
   --to V --source URL` shows a preview, writes config and lock and removes the
   manifest in one transaction. `rollback` restores the manifest.

## Limits

- Signed tags are not implemented. Packaging (`pyproject.toml`) is declared and
  its entry point is tested. CI job `packaged-entry-point` builds the wheel in a
  clean environment, installs it in a fresh one and runs `ai-dev --help` and
  `tests/packaging/smoke.py` on Ubuntu 24.04 and Windows 2025 (passed at
  `f1f2190`). Not shown: install of a real release, offline cache from that
  install, upgrade and rollback of an installed package.
- The package name `cli` is generic and may collide in a shared environment.
- The renderer in the cache runs as Python code in the CLI process after the
  digest check. The digest protects against change after trust. It does not
  show that the trusted release is safe.
