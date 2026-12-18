# Work remaining

- [x] T-01 Reproduce empty results, attachment, stale inputs and missing comparison on the engine (F-01 to F-03, F-05).
- [x] T-02 Diagnose delivery with a synthetic native probe (F-04).
- [x] T-03 Probe harness metadata and delivery cases. Flagged handback and interactive sessions stay unverified (T-09).
- [x] T-10 Make concurrent hook writes safe (AC-022). Do this first.
- [x] T-04 Correlate, authorize and capture the handback; install and check the hooks (AC-007, AC-010 to AC-012, AC-016, AC-017).
- [x] T-05 Implement report validation and input binding (AC-001 to AC-004, AC-014, AC-015, AC-018, AC-019, AC-021).
- [x] T-06 Require traceable comparison and safe recovery (AC-005, AC-006, AC-009, AC-020).
- [x] T-07 Update CLI and orchestration guidance (AC-008).
- [x] T-11 Compare delivered and evaluated content (R4, AC-029).
- [x] T-12 Require every relevant reviewer and security invocation (R5, AC-030).
- [x] T-13 Identify findings by ID, rule and location (R6, AC-031).
- [x] T-14 Keep the worst result of parallel reviews in any delivery order (AC-032). Independent review pending.
- [ ] T-08 Add the pasted command warning and test it in the CLI and VS Code (AC-013). Done and tested natively with `claude -p`; the VS Code extension interface is not tested.
- [x] T-09 Run regression and native checks, record evidence and request independent review. The independent review of 6aa4b21 gave GO (decisions.md, M-11).
