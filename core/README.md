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
