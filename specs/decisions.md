# Maintainer decisions — final closure

Recorded 2026-12-14. The maintainer explicitly approved D1–D6 after review of de227c4. G1 baseline 60e19f6 remains intact. This authorization covers closure of existing tasks, not G3, final release or merge.

| ID | Approved disposition | Scope |
|---|---|---|
| D1 | Authorize an immutable validation pre-release tag in my-skills. | T-18 / AC-08 / REQ-026–029. Suggested v2.0.0-rc.1 if available and supported. Use a tested candidate revision, record full commit and content digest, verify acquisition over actual authorized HTTPS. Never move or overwrite a tag. No final release, merge or new cost. |
| D2 | Multi-epic execution remains in v1 only; native v2 operates on one spec per run. | G2 disposition for FLOW-06/07/08. Preserve dependency-aware planning and ordering within a v2 spec (REQ-006) and the v1 path. |
| D3 | Infra proposes sensitive configurations; a human applies them or authorizes a safe mechanism. | G2 disposition for ROLE-15 and DA-037. Keep default settings protection; retain environment preparation and proposals. No blanket permission widening or self-approval. |
| D4 | EF migrations remain an optional usable v2 extension. | EF-01 v1-only disposition is rejected. Reuse existing procedure with project opt-in, approved scope, disposable/local non-production database and applicable safeguards. Demonstrate representative safe use; no mandatory EF dependency or arbitrary shell access. |
| D5 | Token comparison remains an internal tool. | G2 disposition for USE-02. No additional native comparison command. Preserve project model configuration, available usage reporting, unknown vs zero and legacy report (REQ-035/036). |
| D6 | Accept the historical excess of review rounds exceptionally and authorize a bounded final review. | PD-010 unchanged. Four past rounds are not precedent. Review the last unreviewed fix, correction delta and previously uncovered mandatory scope (adapters/templates/schemas/skills/legacy reconciliation). At most two correction rounds in this explicitly authorized closure cycle; preserve historical counters. If a mandatory blocker remains, report it once and stop affected work. Optional suggestions are nonblocking. |

## Closure work

T-13, T-20, T-23 and T-24 need additional correction/evidence. T-18 is authorized, not passed. T-21 needs D2–D5 dispositions and optional EF usability evidence. T-25 remains pending until required evidence is complete. T-26 is human only.

- T-13: address credential exposure through broad search or relevant read paths with native controls or safe denial. Test representative dummy secrets. No custom sandbox. Distinguish actual enforcement from instructions and disclose limitations; REQ-021/AC-06 remain binding.
- T-18: create one immutable validation candidate tag and verify actual HTTPS acquisition, pin, digest and associated checks. Do not move a tag or publish an additional tag without authorization.
- T-20: identify exact compatible framework/starter revisions and native installation/migration evidence. Rerun affected cases where changes invalidate previous evidence.
- T-23: complete native PR-feedback correction path, including triage, scoped change, verification and review. Label GitHub stubs honestly.
- T-24: exercise missing native acceptance cases (stale approval, eligible MUST exception with actual authorized human input when required, critical finding and CI retry) safely in disposable fixtures. Record actual GitHub CI integration evidence where required by T-12/T-25; simulated provider responses are not real GitHub evidence. Never impersonate maintainer approval. Consolidate any precise unavailable input/access blocker; continue independent work.
- T-25: record exact tested SHAs per scenario, complete bounded independent review and applicable Linux/Windows CI, reconcile traceability. Keep incomplete outcomes partial/blocked, not pass. Preserve historical evidence and avoid rerunning unrelated accepted work.

D1–D6 do not waive mandatory requirements, authorize G3 or approve other scope changes.

## Final bounded correction and interactive acceptance — D7–D10

Recorded 2026-12-15. The maintainer explicitly approved D7–D10 after reviewing code candidate ce0d46eaf9d292f09d1c3f215df4ddb314da5ae8 and evidence HEAD 5268c56ceb65eb4a43361f9459e5d5e3df3fb4be. G1 and PD-010 remain unchanged.

| ID | Approved decision | Scope |
|---|---|---|
| D7 | Authorize exactly one additional correction round, limited to R-1, R-2 and F5, prioritizing simplification. | T-13 / REQ-021 / AC-06: close unsafe Git exclusion interpretation and credential disclosure through renamed-file history. F5: align Copilot profile and documentation concerning no merge (PD-011, REQ-045/047). Prefer conservative refusal of unnecessary or unverifiable operations and native safeguards, not a larger command interpreter, new broker or sandbox. Preserve required workflow functionality. Add focused positive/negative regression tests using dummy credentials. One independent delta verification of this correction, not a new full review. Preserve D6 and historical counters. If a mandatory defect remains, record it and stop affected work; no further correction round is authorized. |
| D8 | Execute outstanding native tests interactively and revalidate C1. | Do not retroactively accept the unapproved headless grant or use blanket/preapproved Bash command-family grants. Human operator evaluates individual tool requests; retain hooks and native safeguards. Use disposable fixtures and dummy data at the corrected candidate; never bypass host or harness restrictions. Revalidate affected A3–A5, A6, B1–B4, C1 and C4; retain C2/C3 only where evidence remains applicable. Record exact framework/starter SHAs, client version, actual result and simulated GitHub responses. |
| D9 | Maintainer will personally perform the eligible MUST exception test. | B4 / T-24 / AC-05. Prepare a disposable fixture and stop at the non-critical STD-1 finding. Provide the exact interactive procedure and expected result. Only the maintainer may enter the approval with their own reason. This is a fixture test, not a real product/security exception, not G3 and not permission for an agent to impersonate the maintainer. |
| D10 | D1 remains valid. | One immutable validation pre-release tag is already authorized; no new approval is needed for that same tag if the corrected candidate has no mandatory defect and passes applicable CI and review. Do not create it prematurely, move it, publish additional tags, publish a final release or merge. Complete actual HTTPS acquisition and integrity/cache checks under T-18. |

### Execution and stop

T-21 remains done on the available D4 and legacy evidence; no reopening without concrete regression. T-12 actual GitHub CI read evidence is retained. Complete the single D7 correction round, focused regression tests and independent delta verification; record candidate SHA and CI. Prepare the interactive fixtures and exact instructions for the maintainer under D8/D9. Where human input is required, stop that test at the handoff and continue independent work; do not count an unrun test as passed. After interactive evidence is supplied, verify it and complete the already authorized T-18 and T-25 work when prerequisites are met. T-26 is human only. Do not seek renewed D1 authorization, introduce requirements, or reopen unrelated accepted tasks. No final release or merge authorization. If D7 fails, report the concrete mandatory blocker once; do not start another correction round.

## Final acceptance — D11

Recorded 2026-12-17. The maintainer formally accepted release candidate `v2.0.0-rc.1`, SHA `42075c91d9136f05606bbf2b0f77dba0fcb2c2e8`, in their own words, after reading the final T-25 acceptance report (`T-25-ACCEPTANCE-REPORT.md`, outside the repository). The maintainer entered this decision directly. No agent entered it.

| ID | Decision | Scope |
|---|---|---|
| D11 | Final acceptance: **GO**. The maintainer explicitly accepts the documented residual limitations U-1 to U-5. | T-25 and T-26 / G3 acceptance component / AC-12 / REQ-044, REQ-045. The accepted baseline is `42075c9`. The later commits change only specifications and native-test runbook files. |

Accepted residual limitations:

| ID | Limitation |
|---|---|
| U-1 | The MUST exception is enforced and consumed by the delivery gate, but `flow deliver` and the pull request body do not display it. This is a missing display field, not a gate defect. |
| U-2 | The critical-finding delivery gate was not run in a native session (static inspection and deterministic tests only). |
| U-3 | CI retry was exercised with simulated infrastructure failures on one revision. No real CI failure and no code-changing fix round. |
| U-4 | A Glob call listed external paths while an external Grep was refused (non-blocking observation). A hook call from a subdirectory was not run natively. |
| U-5 | Linux has CI evidence only. There is no native Linux session evidence. |

Closure rules in force:

- The development and acceptance phase is closed. No framework code change, no reopened task, no repeated acceptance test, no redesign and no new correction cycle.
- D11 does not authorize a merge of PR #1, a final release or any further tag. Each needs a separate explicit authorization. The pull request stays a draft until then.
- The remaining nonblocking observations stay recorded and are not fixed: O1–O3, the A6 observations, the B3 observation about `flow ci` and `flow rerun`, and the runbook text about `must_exceptions` (U-1).
