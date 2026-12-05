# ai-dev CLI

Requires Python 3.10 or newer; no downloaded Python dependencies.
Run the executable `ai-dev` from a pinned checkout. The CLI does not create
Git branches, execute provider agents, ask for credentials or make network calls.

```sh
./ai-dev init --root /path/to/project --adapter claude-code
./ai-dev migrate --root /path/to/legacy-project --dry-run
./ai-dev migrate --root /path/to/legacy-project
./ai-dev adapter add github-copilot --root /path/to/project
./ai-dev check --root /path/to/project
./ai-dev doctor --root /path/to/project
./ai-dev upgrade --root /path/to/project --dry-run
./ai-dev upgrade --root /path/to/project
./ai-dev rollback --root /path/to/project
```

Migration installs v2 alongside v1. It does not convert in-progress v1 state
or remove legacy assets. Existing project guidance remains yours. If absent,
the CLI creates a project-owned AGENTS.md that rollback deliberately retains.
The manifest tracks generated files by digest. Upgrade or rollback rejects
unmanaged collisions and local drift rather than overwriting those changes.
Rollback reverses the last successful install or update, not arbitrary Git
history. Dry runs make no directories or files.

An interrupted transaction refuses subsequent writes. Before recovery, back up
the project and inspect the journal with the maintainer. The serialized
before-images are only for the listed managed paths. Verify that there is no
running writer before repairing those paths and clearing a stale journal or
lock. The CLI expects a trusted workspace with no concurrent external writer.
Treat printed `doctor` CLI presence as discovery, not native runtime validation.
