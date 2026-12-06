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
