# Portable core

The manifest versions and describes the portable layer. Section headings,
JSON properties, and skill names are contract identifiers. A harness adapter
reads this root and produces a provider view; the reverse dependency is absent.
Do not add provider commands, model names or provider-only metadata here.
The legacy marketplace remains independently consumable.

- **agents/**: role contracts and skill references.
- **skills/**: open Agent Skills directories.
- **workflows/**: explicit phase transitions and prerequisites.
- **scripts/**: deterministic runtime checks and state operations.
- **policies/**: role capabilities and delivery decisions.
- **schemas/**: versioned JSON contracts for persisted and exchanged data.
- **templates/**: full and reduced specification templates.
- **extensions/**: optional skills that a project selects; `grill-me` is always installed.

`workflows/entries.json` defines the seven public entry points of the native path. The other workflow
files and `scripts/engine.py`, `reference_host.py`, `broker*.py` and `runner.py` are the earlier
host-driven runtime. It stays in the tree with its tests; the native path does not call it.
