# my-skills 2.0 architecture specification

> Historical record. The approved design is [specs/architecture.md](../../specs/architecture.md).
> For the current implementation, read [Architecture](../architecture.md).

Status: accepted for implementation on the feature branch; not approved for
release or merge. Baselines: my-skills `b6f85c1`, ai-starter-kit `50f7ce8`.

## Scope and compatibility

V2 separates the development process from its execution harness. The canonical
core lives under `core/`; generated harness files are views, not sources.
Use `AGENTS.md` for repository navigation and rules, and one open-format
`SKILL.md` per reusable procedure. Project-specific rules and epics remain in
the consumer repository. Existing installs, marketplace identifiers, command names,
and saved `.flow/` runs continue to use the unchanged v1 path until the
project explicitly adopts v2. Never rewrite or infer v2 continuation state
from an incomplete v1 session. Separate the v2 namespace from legacy commands.

## Baseline survey

The workflow plugin exposes six commands and four agent definitions. The
analyst, architect, and implementer responsibilities are repeated between
interactive commands and subagents. The planner is a read-mostly specialist.
The 742-line execution skill also owns orchestration, state, Git and CI.
Both mandatory spec findings and late findings can currently be advisory;
specialist consensus can grant a MUST exception. The QA command assumes local
processes and permits writes to a local database. Those specific behaviors
must change in v2, not be copied. The repository already contains HTTP helper
tests, reusable review and interview skills, and a PowerShell token report.
The starter kit installs the marketplace plugin, provides a generic
`CLAUDE.md` and stack-neutral standards, and does not ship application code.

## Layers and dependency direction

| Layer | Owns | Does not own |
|---|---|---|
| agents | Role, input and output contract, allowed capabilities | Repeated procedures |
| skills | Reusable procedures opened on demand | Authorization or orchestration |
| workflows | Ordered stages, transition prerequisites, retries and handoffs | Harness tool identifiers |
| scripts | Deterministic checks, state and file operations | Product or exception decisions |
| policies | Authority, acceptance rules and execution boundaries | Provider prompts |
| schemas | Versioned state, role results, exceptions, evidence and manifests | State mutations |
| adapters | Deterministic rendering and provider-specific enforcement or declared limitations | Canonical role rules |
| evals | Baseline fixtures, mandatory gate and compatibility regressions | Credentials or live customer data |

Adapters depend on core; core never imports adapter assets. Preserve licenses
and attribution when reusing skill content. Generated files have stable content
and drift is a validation failure. Do not put secrets or raw transcripts into
state, test fixtures or pull requests.

## Roles and capability contract

| Role | Responsibility | Default mutation rights |
|---|---|---|
| Orchestrator | Order work, open decisions, route independent work, validate handoffs | Run metadata and evidence, never approve exceptions or merge |
| Analyst | Specify outcomes, scope, constraints and acceptance | Analysis artifact only |
| Architect | Compare options and plan dependencies, interfaces and slices | Plan and proposal artifacts only |
| Developer | Implement one scoped slice, run checks, report evidence | Product changes within the slice |
| Tester | Independently verify acceptance and regressions | Isolated test resources and evidence only |
| Infra | Prepare development and CI configuration | Approved infrastructure paths; no deploy by default |
| Security | Perform defensive assessment, classify findings | Findings evidence only |
| Reviewer | Review spec and standards, report full or delta findings | Findings evidence only |

Provider tool names are adapter implementation details. A prompt is not a
security boundary. API-mediated actions must be allowed by an external
capability check; any provider without adequately scoped tools and isolation
must not be advertised as safe for unattended write or test execution. Do not
grant arbitrary shell or network access as a substitute for capability checks.
No role gains merge, production, credential, or exception-approval authority.

## Lifecycle and evidence

1. Discover repository conventions and build the rule register. Conduct
   independent analyst and architect rounds before exposing either answer.
2. Record conflicts, one cross-check or counter-argument per question, and
   human decisions as `DA-###`. Park unresolved critical questions; continue
   independent work. Plan named slices and verification before code.
3. Scope each slice by files, criteria and rules. Return only the needed
   context and structured results: done, blocked, or handoff. Preserve the
   checkpoint so a session can resume without transcript history.
4. Use isolated, disposable test data and an explicit test environment. Record
   commands, results, criteria, evidence references and the reviewed revision.
5. Full review establishes a baseline; delta review rechecks open findings and
   reviews the fix. A newly discovered critical finding blocks even when late.
   All mandatory criteria must pass with evidence. An exception to a MUST rule
   needs explicit human approval tied to the rule and recorded as a decision.
   A failed or missing gate never permits delivery. Draft PRs may show
   unfinished work and must not imply readiness. Merge remains a human action.
6. Preserve ASD-STE100 for technical prose and provider-neutral token counters
   with unknown values distinguished from zero. Keep the legacy transcript
   report available; do not invent telemetry a provider does not return.

State is versioned, validates inputs, and writes atomically. Write operations
refuse unsafe paths and conflict instead of overwriting unmanaged files.
Migration and upgrade support no-write previews, a deterministic plan, ownership
manifest, and rollback scoped to files the framework owns. Version mismatch or
unexpected edits fail without destructive overwrite.

## Verification and release boundary

Require isolated unit and integration tests, baseline comparison, fixture-based
behavioral evaluations, generated adapter validation, and real provider
compatibility evidence or an explicit unverified status. No production dataset,
deployment, default branch change or automated merge is in scope.
