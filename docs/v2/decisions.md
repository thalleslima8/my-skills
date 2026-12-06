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
| DA-008 | Claude Code is the only required native harness for this release. GitHub Copilot native validation is DEFERRED — NOT VALIDATED. | Maintainer work order on PR #1. Adapter and core contracts stay harness-independent; no compatibility is claimed and no subscription is required. |
| DA-009 | Compare managed text with CRLF converted to LF; compare binary content byte for byte. | A Git checkout must not appear as drift. Existing manifests stay valid because rendered assets are LF. |
| DA-010 | Protect the legacy surface with a committed digest lock and recorded approvals. | A pinned commit comparison would block all later maintenance. |
| DA-011 | A fix round keeps the run counters, moves to a new revision and the delta review, and stores a blocker when two rounds per kind are used. | The integration decision on PR #1 confirms that late MUST findings block and that exhaustion must persist. |
| DA-012 | Acquire releases as Git blobs of tag `v<version>`, key the cache by content digest, and pin first use only by typed commit confirmation. | No checkout or hooks run on untrusted content. Signed tags stay optional and are not implemented. |
| DA-013 | `.ai-dev/config.json` is the only source of executable project commands, as structured argv with explicit `null` for an undefined command. `lock.json` is written only after resolution. The configuration cannot relax core policy. | Integration decision on PR #1. One root for intent and one for resolution; no shell and no competing command lists. |
| DA-014 | Approvals are one-use challenges bound to operation, rule, scope, content digest, policy digest, repository, revision and expiry. A verifier object checks a signature against trusted signers. The library creates and reads no key. | Integration decision on PR #1. A passphrase, an unlocked agent or a terminal alone is not evidence of a human act. |
| DA-015 | A runner is an interface. The Docker backend builds one fixed command (no network, read-only root, no capability, no socket, digest-pinned image, one scoped copy) and fails closed when Docker is missing. | Docker stays optional. Missing Docker blocks only the operation that needs it. |
| DA-016 | `ai-dev run` is the opt-in v2 launcher. Capabilities start disabled. Native sessions are refused until the bypass tests are validated; `--simulate` runs scripted stages through the pinned engine. | A plugin command inside an existing session does not have the same boundary (e13-threat-model.md). |
| DA-017 | A composition is an ordered list of the permanent workflows. Fix-round counters live in the run and survive workflow changes. A CI round returns to the delivery gate. | Integration decision on PR #1. No ninth role and no duplicate instructions. |
