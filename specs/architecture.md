# Hybrid architecture

Status: consolidated draft for G1. PD-001–016 govern this design.

## Boundaries

my-skills supplies canonical definitions, reusable procedures, workflow coordination instructions, deterministic validation/gates, checkpoints, distribution and adapters. Claude Code executes agents, sessions and tools with native permissions. Other harness adapters may expose equivalent entry points; Copilot native validation is deferred. No mandatory custom broker, model launcher, sandbox or Docker. Reuse existing components only where they support approved requirements; do not remove existing security controls without identifying the replacement or limitation.

| Layer | Responsibility |
|---|---|
| Agents | Eight role contracts and scoped responsibilities; participation matrix in product.md |
| Skills | On-demand procedures including EARS/Gherkin, mediation, planning, testing and review |
| Workflows | Seven user entry points, stages, conditional participants, gates and bounded retries |
| Policies | Rule hierarchy, quality levels, authority and safety |
| Schemas | Versioned specs, decisions, checkpoints, results, evidence and configuration |
| Scripts | Deterministic checks and safe file/state operations |
| Adapters | Render canonical definitions and connect native harness capabilities |
| CLI | Manage framework installation, migration, diagnosis and versions |
| Templates/evals | Project artifact patterns and regression/acceptance fixtures |

## Technical starting point

Retain Python/JSON and the existing core/adapter/CLI layout where useful; these are implementation choices, not immutable product requirements. Use .ai-dev/config.json and lock.json as existing configuration starting point. Keep structured commands, ownership, integrity, no-write previews and atomic state updates. Do not duplicate canonical procedures in provider prompts. Project rules remain in the project; load relevant content progressively. Role instructions do not constitute an OS security boundary. Use actual harness permissions and separated test resources; disclose unsupported guarantees and block operations requiring missing safeguards.

The previous broker edit-size decision DA-029, custom runtime requirements and native launcher wiring are historical design issues, not mandatory product features under PD-001/011/013. Reconcile their code and safety implications during gap analysis; do not remove code now or waive unrelated controls.

## Repository boundary

my-skills owns framework assets. ai-starter-kit owns project template artifacts and onboarding; no duplicate framework implementation. Existing projects can adopt independently. Preserve v1 opt-in compatibility and approved protected legacy maintenance.
