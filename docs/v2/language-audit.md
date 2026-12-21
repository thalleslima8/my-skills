# Language and naming audit

Audited: all tracked files at `ab4bed0` (tip of `docs/v2-documentation-overhaul`, pull request #8).
Status: L-01 to L-04 and the automated check are implemented, with the recommended option of each,
after the maintainer asked in the working session to complete the standardization. The sections below
describe the state at the audited commit.

The policy that this audit applies is in [Contributing](../CONTRIBUTING.md#language-and-naming-policy).

## Method and limits

- Searched for accented letters, `arquiteto`, `DEVE`, `DEVERIA`, `PODE` and a list of common unaccented
  Portuguese words.
- Extracted file names, Python names and JSON keys. Read the list of word parts.
- Checked Python function and class names for snake_case and PascalCase: no deviation.
- Read ID prefixes, CLI subcommand registrations, `name:` fields and commit messages.

Limits: a Portuguese word without accents and outside the list can be missed. Constant names were not
checked by a tool. Other repositories (ai-starter-kit, consumer projects) were not audited. ASD-STE100
conformance of the English text was not reviewed.

## Result

The repository is already almost completely English. One public identifier is not English:
`arquiteto`. No commit message has non-English text.

## Occurrences by class

| Class | Where | Action |
|---|---|---|
| Public identifier | `arquiteto` command and agent (v1) | L-01 |
| Translatable text | `ERRO:` prefix of the API client script | L-02 |
| Invalid reference | v1 command names inside v2 extensions | L-03 |
| Policy gap | v2 has no rule for the language of consumer artifacts | L-04 |
| Compatibility reference | `DEVE`, `DEVERIA`, `PODE` in `code-review`, `flow-execution`, `register-rules`, `parity.md`, `obligations.txt`, `legacy-reconciliation.md` | Keep. They read rules that consumer projects wrote in Portuguese |
| Compatibility reference | ai-starter-kit headings in `migrate-legacy-claude` (`Stack e camadas específicas do projeto`, `Testes`, `Convenções de commit`, `Convenções de código`) | Keep. The template is Portuguese by design |
| Compatibility reference | `DA-###` decision prefix (from the Portuguese "decisão arquitetural") | Keep. Consumer epics and this repository persist it |
| Language support | Portuguese EARS and Gherkin words in `core/scripts/specs.py` and `ears-gherkin`; `ste-writing`; `controlled-writing-flags` (`pt-br.md`, `check_ste.py`); Portuguese trigger phrases in the `api` skills | Keep |
| Language support | "pt-BR when it is Portuguese" in v1 commands | Keep. Replies follow the user |
| Multilingual test data | `tests/v2/fixtures/templates/`, `test_specs.py`, `test_extension_skills.py` | Keep |
| Historical record | `CHANGELOG.md`, `docs/v2/proposals/*.patch`, `specs/`, `evals/` | Keep |

Names that comply and stay: `spike`, `flow`, `qa`, `infra`, `planner`. They are established public
names. A preference for another English word is not a documented reason to rename them.

## Rename and change inventory

### L-01: `arquiteto` to `architect` (v1, public)

v2 already uses `architect`. Only v1 is affected.

Public and persisted uses: `/arquiteto`, the namespaced `workflow:arquiteto`, and
`subagent_type: "arquiteto"`. Consumer projects can name them in instruction files, permission settings
and local commands. This audit did not check any consumer project, and did not check whether run files
under `.flow/` record the agent name.

| Option | Effect | Cost |
|---|---|---|
| A (recommended) | Add `architect` command and agent as canonical. Keep `arquiteto` as deprecated aliases until the next major version of the `workflow` plugin | Both names show in the listings during the period |
| B | Rename without aliases | Breaks existing projects. Conflicts with `AGENTS.md` |
| C | Keep `arquiteto` | One permanent exception to the policy |

Impact of option A:

- `plugins/workflow/commands/` and `agents/`: new files; the old files become thin aliases.
- Callers: `commands/flow.md`, `analyst.md`, `infra.md`, `spike.md`; `agents/analyst.md`; skills
  `flow-execution`, `domain-modeling`, `migrate-legacy-claude`.
- Metadata: `plugin.json`, `marketplace.json`, plugin version.
- Pinned paths: `evals/baseline/legacy-lock.json` (approval needed, see
  [Legacy surface maintenance](legacy-maintenance.md)), `evals/parity/obligations.txt`,
  `evals/parity/review.txt`, `docs/v2/parity.md`.
- Documentation: `docs/legacy/README.md`, `docs/agents.md`, `docs/CONTRIBUTING.md`.
- The copy of `domain-modeling` in `core/extensions/` (see L-03).

Validation: `scripts/legacy_guard.py check`, `scripts/parity.py check`, `tests/v2`. In a native Claude
Code session: both command names, and a `/flow` mediation round that calls the new agent name. Then
upgrade the plugin in a project that used the old name, and roll it back.

### L-02: `ERRO:` to `ERROR:`

`plugins/workflow/skills/api/scripts/api.py`, its copy in `core/extensions/local-api-client/`, both
skill texts and two assertions in `test_api.py`. A project script that matches the prefix would stop
matching it. The exit code stays 2. Recommended: change, with a CHANGELOG entry.

Validation: the legacy API suite, `test_extension_api.py`, `legacy_guard.py` approval.

### L-03: v1 command names in v2 extensions

`/arquiteto`, `/analyst`, `/flow`, `/spike` and `/grill-me` appear in `domain-modeling`, `grill-me`,
`design-an-interface`, `controlled-writing-flags` and `local-api-client` under `core/extensions/`.
Except for `grill-me`, which v2 installs as `/v2-grill-me`, these commands exist only with the v1 plugin. In a project that has only v2,
the references do not resolve. The "Under /flow's execution mode" section of `design-an-interface`
describes a v1 run.

`test_extension_skills.py` requires the `grill-me`, `domain-modeling`, `design-an-interface` and
`loop-me` copies to be equal to the v1 files. A correction needs a decision:

| Option | Effect |
|---|---|
| A (recommended) | Make the shared text conditional ("with the v1 `workflow` plugin, `/flow`"), in both copies |
| B | Let the v2 copies differ and narrow the equality test |

Either option changes files under `core/`, so it needs a new release. Published tags stay unchanged.

### L-04: language of consumer artifacts in v2

`core/skills/controlled-writing` says "Write unambiguous English for technical artifacts". The policy
says that consumer artifacts follow the language of the project. The optional
`controlled-writing-flags` extension already does that; the core skill does not, and
`project-config.json` has no field for a language.

Recommended: change the skill text to use the language of the existing document or of the project
instructions, then English. Do not add a configuration field yet. This changes model behavior and needs
a new release and native validation.

## Automated check

Recommended, in the L-01 pull request or after it: one test in `tests/v2` that fails when

1. a skill, agent or command file name is not kebab-case, or differs from its `name` field; or
2. a `/command` in a shipped prompt does not exist in its surface (v1 or v2), outside an explicit
   list of exceptions.

Do not add language detection. It would reject technical terms and the Portuguese fixtures.

## Decisions taken

1. L-01: option A. `architect` is canonical and `arquiteto` is a deprecated alias.
2. L-02: changed.
3. L-03: option A. The shared text names the v1 commands as v1 commands, in both copies.
4. L-04: the core skill text changed. No configuration field was added.
5. The automated check is `tests/v2/test_naming.py`. It reads command references in backticks and
   `subagent_type` values. It does not read references without backticks.

Differences from the proposal: `parity.py` skips the two alias files, which carry no obligations of
their own. The verdicts in `evals/parity/review.txt` keep the old path, because they are historical
evidence.
`migrate-legacy-claude` still lists `arquiteto` in one example: the B1 record pins the digest of that
file, and a test checks it. The skill reads the actual directory listing, so the alias resolves.

## Verification after consolidation

Claude Code 2.1.352, Windows 11, 2026-12-19, at `c405ab1`. Transcripts stayed on the operator's machine,
because this repository holds no transcripts. *Native* means a real Claude Code session with a model. GitHub was the
repository's simulated `gh`; no result here is evidence about GitHub itself.

| Scenario | Kind | Result |
|---|---|---|
| `/flow` execution of two epics, with a project-local `architect` decoy | native | Both committed, pull request opened on the stub. The run called `workflow:architect`; the decoy did not answer |
| `/workflow:arquiteto` command, and a project instruction that names the `arquiteto` agent | native | Both work |
| Deny rule `Agent(workflow:arquiteto)` | native | Blocks the old name. **Does not block `workflow:architect`** |
| Project agent named `architect` | native | **It takes the unqualified name.** `workflow:architect` reaches the plugin |
| `controlled-writing` on English, Portuguese and French documents, and a new document | native, as a project skill | Each file kept its language; the new one used the declared French. The 2.0.1 text gave the same result, so this does not show a difference |
| `/flow` execution again, after the calls became `workflow:architect` | native | At `b393851`: both epics committed, pull request opened on the stub. Every agent call used the `workflow:` name |
| Plugin install, update 0.12.0 to 0.13.0, rollback | client, no model, directory marketplace | Works. Without a version change, `plugin update` reports "already at the latest version" |
| `ai-dev` init 2.0.1, upgrade to a disposable 2.1.0, rollback, migrate, rollback | deterministic, local release | All exit 0. User files kept; the v1 files were restored byte for byte |

After the final review, the specification sentence of `controlled-writing` was corrected, because it said
that Portuguese section headings pass the check. The scenario ran again on 2026-12-20 with the corrected
text, the one committed in `2e548f3` (native, Claude Code 2.1.352, project skill): the English, Portuguese and French documents kept
their language, the new document used the declared French, and a specification written in Portuguese,
with English headings, passed the specification check with no error. This replaces the
`controlled-writing` row above. The 2.0.1 text was not run again, so the scenario still shows no
difference from 2.0.1.

The `ai-dev` cycle also ran with the real content on 2026-12-20: tag `v2.0.1` and core 2.1.0 at
`61122e4`, in a temporary fixture repository (deterministic, no model). Init, upgrade, rollback, migrate
and rollback passed; the upgrade changed the `controlled-writing` text; the rollback of `migrate` kept the
`AGENTS.md` that it created, as [Migration](../migration.md) says.

Not verified: an update through a Git marketplace, a `Skill(...)` deny rule on the command name, and a
`/v2-*` run with the changed core.

## Version recommendation

Approved and applied on 2026-12-20, before the merge.

| Component | Before | New | Reason |
|---|---|---|---|
| `workflow` plugin and marketplace | 0.12.0 | 0.13.0 | New canonical names with aliases, and a changed error prefix. Before 1.0.0 a minor version covers this |
| `dotnet`, `writing` plugins | 0.1.0, 0.3.0 | unchanged | No file changed |
| v2 core and CLI package | 2.0.1 | 2.1.0 | `controlled-writing` behaves differently; extension texts and one error prefix changed. No schema or CLI change |

"Next major version" for the removal of the alias means 1.0.0 of the `workflow` plugin.

0.13.0 had to be applied before the merge: the marketplace serves the default branch, so existing 0.12.0
installs would get nothing while the number stayed. 0.13.0 also delivers the `migrate-legacy-claude` change that entered after
tag `v0.12.0`.

## Maintainer decisions of 2026-12-20

The maintainer approved, for candidate `fbe6814`:

- the legacy lock update for the 19 legacy files, recorded in `evals/baseline/legacy-lock.json`;
- `workflow` and marketplace 0.13.0, and v2 core and CLI 2.1.0;
- the runner image pin `sha256:2250ab58be81eeb3fc8bf1aed26c0cf3f3067a82646d2d769e032613e7432d7f`, see
  `core/runner-image.json`. No cryptographic signature of the image or its attestation was verified;
- the summaries added to the released CHANGELOG sections.

This approval does not accept the defects D-01, D-02 and D-03 for a future release. The image pin fails CI
again at the next upstream rebuild, see D-11 in the [defect backlog](defect-backlog.md).
