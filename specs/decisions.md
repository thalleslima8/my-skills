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
