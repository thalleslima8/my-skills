# Glossary

Terms of My-Skills v2, release 2.0.1. Terms marked (v1) belong to the plugins.

| Term | Meaning |
|---|---|
| Acceptance criterion (`AC-…`) | An observable Given, When, Then result that a requirement needs. A MUST criterion needs a `pass` with a reference before delivery |
| Adapter | Code that renders the core into the files of one harness, for example Claude Code |
| ADR | Architecture decision record of a project |
| `ai-dev` | The command-line tool. It installs releases, keeps run state and checks gates. It runs no model |
| Approval record | A local record that the harness reported a typed approval. It [does not identify a person](governance.md#approval-records-and-human-identity) |
| Blocker | A recorded reason that stops product changes and phase progress. No command removes it |
| Brief | The text that the orchestrator gives to a role: task, paths, rule IDs, expected result |
| Core | The canonical definitions in `core/` |
| Credential file | A file that the hooks recognize by name, for example `.env` or `*.pem` |
| `DA-###` | A recorded decision |
| Delivery gate | The checks of `ai-dev flow deliver` |
| Digest | SHA-256 value of content. An approval names the digest of the approved specification sections |
| EARS | A fixed sentence form for requirements: "When …, the system shall …" |
| Entry, workflow | One of the seven `/v2-*` processes and its phases |
| Epic (v1) | A unit of work that `/flow` implements |
| Exception | A typed decision that accepts one MUST violation or a changed test rule (`TEST-B`) |
| Extension | An optional skill that a project selects |
| Finding | A review result with ID, severity, level, rule, location, evidence and correction |
| Gate | A check that must pass before the next step. G1, G2 and G3 are the [human decisions](governance.md#human-decisions) |
| Harness | The program that runs agents and tools, for example Claude Code |
| Hook | A project setting that makes the harness call `ai-dev` on an event |
| Late finding | A finding in code that the fix did not change, reported after the first review |
| Lockfile | `.ai-dev/lock.json`: version, commit, content digest and managed files |
| Managed file | A generated file that the CLI tracks by digest. Do not edit it |
| Phase | A step of a workflow, with its own write permission and skills |
| Pin | The trusted commit and content digest of a release |
| Progressive disclosure | Give a role only the text that its current step needs |
| Requirement (`REQ-…`) | One EARS sentence with a level |
| Role | One of the eight agent contracts, for example Developer or Reviewer |
| Rule level | MUST, SHOULD or MAY. See [Governance](governance.md#rule-levels) |
| Run | One execution of a workflow, with state in `.ai-dev-state/` |
| Scope paths | The files that the implementation of a specification can change |
| Severity | `critical`, `high`, `medium` or `low`. A critical finding always blocks |
| Skill | A procedure in a `SKILL.md` file |
| Slice | A bounded part of a plan that one developer call implements |
| Snapshot | The digests of the files that a run changed. A review or verification is valid for one snapshot |
| Specification | `specs/<id>/`: requirements, acceptance criteria, scope paths and records |
| Stale | A result for content that changed afterwards. It approves nothing |
