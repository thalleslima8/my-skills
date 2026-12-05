# Architecture decision register

These are implementation decisions for this draft. They do not grant any
exception to a project MUST rule.

| Decision | Choice | Rationale |
|---|---|---|
| DA-001 | Add an opt-in v2 alongside unchanged v1 surfaces. | Existing users can keep command names, plugin installers and pending sessions. |
| DA-002 | JSON contracts and Python standard library for the portable runtime and CLI. | Deterministic validation and few setup prerequisites; no provider SDK in core. |
| DA-003 | Versioned graphs plus trusted state and scoped stage reports. | Resumption is based on durable records rather than chat context. |
| DA-004 | Generate Claude Code and GitHub Copilot read-only profiles and one shared skill tree. | Native profiles must fail closed when no trusted write and test host is connected. |
| DA-005 | Require evidence at the current revision and authenticate MUST exceptions outside agent sessions. | A model claim, specialist agreement or earlier green check cannot authorize release. |
| DA-006 | Make installation additive with file ownership, digest checks and rollback. | Updates must not replace project instructions, legacy workflows or edited files. |
| DA-007 | Defer an unattended release until provider and isolation smoke tests run. | Deterministic contract checks do not prove native agent behavior or sandbox enforcement. |
