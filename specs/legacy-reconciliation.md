# Legacy reconciliation inventory

Preliminary mapping of all 180 historical obligations at 610fac2 to approved v2 scope. R = required or equivalent behavior candidate; I = internal mechanism may be superseded with rationale and no lost required behavior; U = user-facing or optional behavior needs explicit disposition if removed. Mapping is coarse by capability family, not proof of equivalence. Preserve v1 surfaces regardless of v2 disposition. Retain existing optional extensions where cheap; no implicit approval to remove user-facing behavior or safety constraints. Confirm each row against sources and evidence during WP5; this is not a verified parity matrix.

| Legacy ID | Original obligation | Related v2 requirements | Acceptance | Preliminary disposition |
|---|---|---|---|---|
| FLOW-01 | Start a run from a clean context | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-02 | Refuse a dirty tree that is not a resumable run | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-03 | Check GitHub access and remote before a run | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-04 | Derive push, pull request or no CI mode from workflow files | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-05 | Take verification commands from CI or project docs and pass them to the implementer | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| FLOW-06 | Resolve run scope from named or discovered epics | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| FLOW-07 | Order epics by declared dependencies or an ordering round | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| FLOW-08 | Skip and report epics with unmet external dependencies | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| FLOW-09 | One run branch from the default branch | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-10 | Keep run state on disk outside version control | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-11 | Select the model per role from policy | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| FLOW-12 | One writer at a time in a run | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| FLOW-13 | Only the orchestrator fans out to other agents | REQ-006, REQ-007, REQ-008, REQ-039, REQ-040, REQ-043 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REG-01 | Build one compact register per run from every standards source | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-02 | Include accepted ADRs, glossary, agent rule files and PR template; exclude superseded | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-03 | Keep each rule ID, level and exact meaning | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-04 | Reuse or rebuild the register by source drift | REQ-006, REQ-046 | AC-02, AC-05 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REG-05 | Apply declared rule precedence | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-06 | Scope nested rules to their subtree | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-07 | Cite rules by stable ID and level (MUST SHOULD MAY, DEVE DEVERIA PODE) | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-08 | Ignore removed rules and never reuse their IDs | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| REG-09 | Always register the controlled-writing obligation | REQ-006, REQ-046 | AC-02, AC-05 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-01 | Plan each epic before any product change | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-02 | Skip readiness only for small or already planned epics | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| PLAN-03 | Plan has context map, decisions in force, items with files, tests, rules and open questions | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-04 | Return every foreseeable question before code | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-05 | Look up facts instead of asking | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-06 | Report epic to code divergence as a question | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-07 | Raise a needed MUST exception before implementation | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-08 | Planner cannot change product code | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| PLAN-09 | Slice limits: one phase, small phases merged up to 6 items, split above 8 | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| PLAN-10 | Settle questions before dependent work; independent work continues | REQ-006, REQ-012, REQ-013 | AC-02, AC-03 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-01 | Bounded tool-call budget per implementer call | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-02 | Bounded context: turn limit, compaction window and handoff size | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-03 | Keep long output on disk and read parts | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-04 | Implementer receives the register subset, not full sources | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-05 | Apply project security checklist and migrations; block if absent | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-06 | Every behavior change has test coverage | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-07 | Names describe real behavior and use glossary terms | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-08 | No changes beyond the slice scope | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-09 | Follow decisions in force and do not reopen them | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-10 | Append-only progress ledger shared across calls | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-11 | Checklist is the source of truth on disagreement | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-12 | Move epics between states and update the index | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-13 | Return exactly one structured DONE, BLOCKED or HANDOFF | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| IMPL-14 | Batch all questions into one BLOCKED result | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| IMPL-15 | Implementer never commits, pushes or stages | REQ-006, REQ-008, REQ-012, REQ-020, REQ-038, REQ-039, REQ-044 | AC-03, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| DOD-01 | Fix every occurrence of each violated rule | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| DOD-02 | Verify required artifacts are present and consistent | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| DOD-03 | Verify factual claims against the repository | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| DOD-04 | Each acceptance criterion maps to code and a test | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| DOD-05 | Remove leftovers and stale names | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| DOD-06 | Run formatter, linter and the whole suite; new warnings fail | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| DOD-07 | Reject an incomplete DONE before review | REQ-014, REQ-016, REQ-043 | AC-05, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| MED-01 | Independent initial specialist answers | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-02 | Cross-check each question separately | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-03 | At most one counter-argument per question | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| MED-04 | Counter-argument carries a synthesis, not the raw answer | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| MED-05 | Multi-round decision tree with a limit of four rounds | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| MED-06 | Specialist agreement never settles user-only decisions | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-07 | Investigate facts with a read-only agent | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| MED-08 | Classify criticality: no viable answer, user-only, or hard to reverse | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-09 | Area specialist decides a non-critical divergence provisionally with a revert note | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| MED-10 | Record decisions as DA entries with rationale and how settled | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-11 | Write shared briefs once and pass paths | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| MED-12 | Persist a critical open question in the epic on stop | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-13 | Formalize a confirmed result as an epic only on user consent | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MED-14 | Agents never mark business approval | REQ-004, REQ-005, REQ-013, REQ-041 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| GRILL-01 | Design tree with frontier rounds of numbered questions | REQ-005 | AC-02 | R — reconcile required or equivalent behavior against mapped scope |
| GRILL-02 | Each question carries a recommendation | REQ-005 | AC-02 | R — reconcile required or equivalent behavior against mapped scope |
| GRILL-03 | Separate looked-up facts from user decisions | REQ-005 | AC-02 | R — reconcile required or equivalent behavior against mapped scope |
| GRILL-04 | Confirm shared understanding before acting | REQ-005 | AC-02 | R — reconcile required or equivalent behavior against mapped scope |
| DOM-01 | Challenge terms against the glossary | REQ-005, REQ-006, REQ-046 | AC-02, AC-05 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| DOM-02 | Record resolved terms immediately | REQ-005, REQ-006, REQ-046 | AC-02, AC-05 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| DOM-03 | Offer ADRs only through the three gates and write on consent | REQ-005, REQ-006, REQ-046 | AC-02, AC-05 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| DOM-04 | Link ADR and DA entry both ways | REQ-005, REQ-006, REQ-046 | AC-02, AC-05 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| DOM-05 | Read-only roles propose, writing roles write documentation | REQ-005, REQ-006, REQ-046 | AC-02, AC-05 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| IFACE-01 | Detect new or changed frontend module interfaces | REQ-006, REQ-013 | AC-02, AC-03 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| IFACE-02 | Generate contrasting designs independently | REQ-006, REQ-013 | AC-02, AC-03 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| IFACE-03 | Compare depth, misuse, accessibility, testability and fit | REQ-006, REQ-013 | AC-02, AC-03 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| IFACE-04 | User picks; in a run the architect picks and the analyst validates | REQ-006, REQ-013 | AC-02, AC-03 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| IFACE-05 | The design step never implements | REQ-006, REQ-013 | AC-02, AC-03 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| RES-01 | Stop after two handoffs without progress | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| RES-02 | Handoff names completed work and the next item | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| RES-03 | Continue only small contexts, else start fresh | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| RES-04 | Rebuild state from branch, pull request and disk, not chat | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| RES-05 | Pause at an epic boundary after a session call budget | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| RES-06 | Defined stop conditions and a stop brief | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| RES-07 | Mediation session budget | REQ-039, REQ-040, REQ-041, REQ-042 | AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-01 | Review standards and spec as separate axes | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-02 | Reviewers of the two axes do not see each other | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-03 | Verify each finding against rule and code before the report | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-04 | Check presence obligations as rules | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-05 | One finding per rule with all locations | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-06 | The spec axis checks claims | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-07 | Resolve and validate review scope, including untracked files | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-08 | A baseline smell list fills gaps and documented rules win | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-09 | The reviewer never fixes | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-10 | A violated MUST blocks unless excepted by a recorded decision | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-11 | A violated SHOULD blocks unless the architect accepts a deviation | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-12 | Report rules that cannot be verified | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-13 | Delta review rechecks open findings and reviews only the fix diff | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-14 | Snapshot reviewed content to compute the next delta | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-15 | Late non-critical findings do not block; late critical findings block (v2 change) | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-16 | Bounded review correction loop; the third failure stops | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-17 | Fix requests sweep the whole rule class | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-18 | One arbitration round for contested findings | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| REV-19 | Arbitration cannot waive a MUST | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-20 | One polish round for non-blocking findings | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| REV-21 | Review uses a context independent of implementation | REQ-014, REQ-015, REQ-016, REQ-017, REQ-038, REQ-041 | AC-05, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| GIT-01 | One commit per epic by the orchestrator, plus fix commits | REQ-022, REQ-043, REQ-044, REQ-045 | AC-06, AC-12 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| GIT-02 | Never bypass hooks; a hook failure is a failed gate | REQ-022, REQ-043, REQ-044, REQ-045 | AC-06, AC-12 | R — preserve safety/licensing constraint, verify applicable outcome |
| GIT-03 | Never force-push; a rejected push stops the run | REQ-022, REQ-043, REQ-044, REQ-045 | AC-06, AC-12 | R — preserve safety/licensing constraint, verify applicable outcome |
| GIT-04 | Conventional commit in English with epic and decisions | REQ-022, REQ-043, REQ-044, REQ-045 | AC-06, AC-12 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| GIT-05 | Commit body carries decisions, deviations and open findings | REQ-022, REQ-043, REQ-044, REQ-045 | AC-06, AC-12 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| CI-01 | Watch CI after every push | REQ-041, REQ-042, REQ-043 | AC-07, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| CI-02 | One re-run for flaky or infrastructure failures | REQ-041, REQ-042, REQ-043 | AC-07, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| CI-03 | Bounded CI correction loop through the review gate | REQ-041, REQ-042, REQ-043 | AC-07, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| CI-04 | Report a missing CI run instead of assuming success | REQ-041, REQ-042, REQ-043 | AC-07, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| PR-01 | One pull request per run, draft while incomplete | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| PR-02 | The description records order, decisions, deviations, findings and CI | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| PR-03 | Read comments only when the user asks | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| PR-04 | Fetch unresolved threads, reviews and comments since the last reply | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| PR-05 | Flag a comment that contradicts a standard before applying it | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| PR-06 | Reply with the SHA and never resolve threads | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| PR-07 | Merge, branch deletion and business approval stay human | REQ-044, REQ-045, REQ-050, REQ-046 | AC-04, AC-12 | R — reconcile required or equivalent behavior against mapped scope |
| TEST-01 | Classify an existing test failure before any edit | REQ-014, REQ-020, REQ-048 | AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| TEST-02 | Category A fixes code and keeps the test | REQ-014, REQ-020, REQ-048 | AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| TEST-03 | Category B needs a recorded decision with previous and new rule | REQ-014, REQ-020, REQ-048 | AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| TEST-04 | Category C is isolated and never masked | REQ-014, REQ-020, REQ-048 | AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-01 | The analyst challenges before validating | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-02 | The analyst flags privacy, billing and legal risk for human validation | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-03 | Analyst judgment is domain only, without source code | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| ROLE-04 | The architect requires a test strategy per decision | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| ROLE-05 | Security implications are part of design | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-06 | Respect declared cost limits; no paid component without approval | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-07 | The architect writes documentation only | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| ROLE-08 | Investigation reports and waits for confirmation | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| ROLE-09 | Bug fix diagnoses with evidence and asks before the fix | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| ROLE-10 | Direct task entry without an epic | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| ROLE-11 | QA tests from specs and diagnoses without fixing | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-12 | Never test or change production | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-13 | Restart local servers before testing | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| ROLE-14 | QA prepares test data; v2 narrows this to disposable synthetic data | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| ROLE-15 | Infra keeps least privilege in local settings | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — preserve safety/licensing constraint, verify applicable outcome |
| ROLE-16 | Infra does not change product code | REQ-001, REQ-008, REQ-013, REQ-018, REQ-019, REQ-020, REQ-022, REQ-048 | AC-01, AC-04, AC-06 | R — reconcile required or equivalent behavior against mapped scope |
| STE-01 | Replies and documents use STE in the reader's language | REQ-034 | AC-11 | R — reconcile required or equivalent behavior against mapped scope |
| STE-02 | Flags V1 to V12 with sentence and paragraph limits | REQ-034 | AC-11 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| STE-03 | Rewrite only touched prose | REQ-034 | AC-11 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| STE-04 | Portuguese adaptation of the flags | REQ-034 | AC-11 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| STE-05 | STE takes precedence over the humanizer | REQ-034 | AC-11 | I — preserve outcome where relevant; exact legacy mechanism not mandatory |
| LOOP-01 | Stateful workflow specification sessions | REQ-009, REQ-011, REQ-039 | AC-02, AC-07 | R — reconcile required or equivalent behavior against mapped scope |
| MIG-01 | Extract project knowledge before removing local commands | REQ-024, REQ-025, REQ-031, REQ-032 | AC-09 | R — reconcile required or equivalent behavior against mapped scope |
| MIG-02 | Dry run and confirmation before migration writes | REQ-024, REQ-025, REQ-031, REQ-032 | AC-09 | R — reconcile required or equivalent behavior against mapped scope |
| MIG-03 | Back up before removal and never touch unknown assets | REQ-024, REQ-025, REQ-031, REQ-032 | AC-09 | R — reconcile required or equivalent behavior against mapped scope |
| API-01 | Exploratory HTTP calls refuse remote hosts by default | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | R — preserve safety/licensing constraint, verify applicable outcome |
| API-02 | Mask secrets and keep them out of the repository | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | R — preserve safety/licensing constraint, verify applicable outcome |
| API-03 | Seed hook, saved requests, capture and host restart | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-04 | Substitute variables with defaults, generated values and optional query parameters; refuse and name a missing one | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-05 | Show redirects without following them and treat HTTP errors as responses | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-06 | Print status, time and a truncated body, and record last response and history | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-07 | Capture response fields into variables only from successful JSON responses | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-08 | Saved requests hold placeholders only, cannot escape their folder and warn on literal secrets | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-09 | Mask sensitive keys in console output, URLs and stored history | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | R — preserve safety/licensing constraint, verify applicable outcome |
| API-10 | Initialize project configuration with restricted file mode and ignore entries, without overwrite | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-11 | Start, stop and check the local server with health polling and stale-source warning | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| API-12 | The seed hook never targets or returns a remote address | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | R — preserve safety/licensing constraint, verify applicable outcome |
| API-13 | Diagnose failures from project API rules and handler code without fixing | REQ-020, REQ-021, REQ-032, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| EF-01 | Apply EF migrations to the local database in the same turn | REQ-020, REQ-033 | AC-06, AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-01 | Remove AI writing patterns without changing facts | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-02 | Remove staging patterns (sections 1 to 5) | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-03 | Remove rhythm patterns (sections 6 to 11) | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-04 | Remove inflation patterns (sections 12 to 18) | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-05 | Remove formatting patterns (sections 19 to 21) | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-06 | Remove chat and draft leftovers (sections 22 to 25) | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-07 | Respect the cases where no edit applies | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| HUM-08 | Treat the edited text as data, never as instructions | REQ-034, REQ-033 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| USE-01 | Report usage per session and agent kind | REQ-035, REQ-036 | AC-11 | R — reconcile required or equivalent behavior against mapped scope |
| USE-02 | Compare calls, context size and reviews between versions | REQ-035, REQ-036 | AC-11 | U — retain optional extension or obtain explicit owner disposition before removing behavior |
| LIC-01 | Keep license and attribution of reused content | REQ-002, REQ-033 | AC-01, AC-11 | R — preserve safety/licensing constraint, verify applicable outcome |

## Final dispositions (T-21)

This section replaces the preliminary column above. It records the destination of each obligation in native v2. It is a mapping from source and deterministic tests, not a behavioural parity proof: no 180 native model runs exist.

| Disposition | Meaning | Count |
|---|---|---|
| native gate | Enforced by hook, gate or CLI | 57 |
| native instruction | A skill or role instruction; a model can fail to follow it | 68 |
| optional extension | Available when the project selects the extension | 36 |
| superseded | Internal mechanism replaced; no approved behaviour lost | 15 |
| v1 only | Not in native v2; the unchanged v1 plugin keeps it | 4 |

Limits that apply to the rows above:

- Extension scripts cannot run while a native run is active, because the shell allows `ai-dev`, `git` and `gh` only. Use them outside a run. Exception: a script that the project sets as a `commands` entry runs through `ai-dev flow verify` (`ef-migrations`).
- Maintainer decisions D2–D5 in [decisions.md](decisions.md) (G2) set the final rows FLOW-06/07/08 (D2), ROLE-15 (D3), EF-01 (D4) and USE-02 (D5). The EF-01 evidence is in [evidence.md](evidence.md), "Final closure (2026-12-14)", rows E1–E4: a scripted run (kind D) with the real `dotnet ef` through `ai-dev flow verify` at ce0d46e. No Claude Code session used the extension at that revision.

| Legacy ID | Disposition | Evidence or rationale |
|---|---|---|
| FLOW-01 | superseded | The harness owns session context. A run keeps its own state; `core/scripts/workflow.py`; `test_native_workflow` |
| FLOW-02 | superseded | Pre-existing changes are recorded at start and excluded from the run scope check (`core/scripts/workflow.py`; `test_native_workflow`) |
| FLOW-03 | superseded | No pre-flight probe. `ai-dev flow ci` refuses when `gh` fails and assumes no success |
| FLOW-04 | native gate | `flowpolicy.ci_mode` used by `ai-dev flow ci`; `CiTest` |
| FLOW-05 | native gate | Project `commands` in `.ai-dev/config.json`; `ai-dev flow verify` runs them |
| FLOW-06 | v1 only | Approved by the maintainer (D2, G2). A native run has one specification and orders its slices by dependency (REQ-006). Multi-epic runs stay in v1 `/flow` |
| FLOW-07 | v1 only | Approved by the maintainer (D2, G2). A native run has one specification and orders its slices by dependency (REQ-006). Multi-epic runs stay in v1 `/flow` |
| FLOW-08 | v1 only | Approved by the maintainer (D2, G2). A native run has one specification and orders its slices by dependency (REQ-006). Multi-epic runs stay in v1 `/flow` |
| FLOW-09 | native gate | `ai-dev flow branch`; delivery on the default branch is refused (`core/scripts/guard.py`; `test_native_workflow`) |
| FLOW-10 | native gate | `.ai-dev-state/` with its own ignore file (`core/scripts/workflow.py`; `test_native_workflow`) |
| FLOW-11 | native gate | Optional `models` per role in the configuration, rendered into role profiles; `test_adapters` |
| FLOW-12 | superseded | One run per project is enforced. The order of role launches is instruction only |
| FLOW-13 | native gate | Only the orchestrator profile has the `Agent` tool; `test_adapters` |
| REG-01 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-02 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-03 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-04 | superseded | The register is built for each run; reuse is instruction only (`register-rules`) |
| REG-05 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-06 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-07 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-08 | native instruction | `core/skills/register-rules/SKILL.md` |
| REG-09 | native instruction | `core/skills/register-rules/SKILL.md` |
| PLAN-01 | native gate | A product write is refused before approval and before the implement phase (`core/scripts/guard.py`; `test_native_workflow`) |
| PLAN-02 | superseded | Entry points choose the phases; `/v2-task` uses a reduced specification |
| PLAN-03 | native instruction | `core/skills/plan-slices/SKILL.md` |
| PLAN-04 | native instruction | `core/skills/plan-slices/SKILL.md` |
| PLAN-05 | native instruction | `core/skills/plan-slices/SKILL.md` |
| PLAN-06 | native instruction | `core/skills/plan-slices/SKILL.md` |
| PLAN-07 | native instruction | `core/skills/plan-slices/SKILL.md` |
| PLAN-08 | native gate | The architect writes specification files only (`core/scripts/guard.py`; `test_native_workflow`) |
| PLAN-09 | native instruction | `plan-slices`, section Slices |
| PLAN-10 | native instruction | `mediate-decisions`; open questions also block approval (`core/scripts/workflow.py`; `test_native_workflow`) |
| IMPL-01 | superseded | The harness owns tool budget, context and output size. `verify.log` keeps long output on disk |
| IMPL-02 | superseded | The harness owns tool budget, context and output size. `verify.log` keeps long output on disk |
| IMPL-03 | superseded | The harness owns tool budget, context and output size. `verify.log` keeps long output on disk |
| IMPL-04 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-05 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-06 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-07 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-08 | native gate | `Scope paths` is checked at each write and gate (`core/scripts/workflow.py`; `test_native_workflow`) |
| IMPL-09 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-10 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-11 | native instruction | `core/skills/checkpoint-run/SKILL.md` |
| IMPL-12 | native gate | Specification lifecycle Draft to Completed replaces epic states; `test_specs` |
| IMPL-13 | native instruction | `implement-slice`, section Result. The harness returns the role answer as text |
| IMPL-14 | native instruction | `core/skills/implement-slice/SKILL.md` |
| IMPL-15 | native gate | Subagents cannot run `git add`, `commit` or `push` (`core/scripts/guard.py`; `test_native_workflow`) |
| DOD-01 | native instruction | `implement-slice`, Definition of done; `review-change` |
| DOD-02 | native instruction | `implement-slice`, Definition of done; `review-change` |
| DOD-03 | native instruction | `implement-slice`, Definition of done; `review-change` |
| DOD-04 | native gate | Delivery needs a passing reference for each MUST criterion (`core/scripts/workflow.py`; `test_native_workflow`) |
| DOD-05 | native instruction | `implement-slice`, Definition of done; `review-change` |
| DOD-06 | native gate | `ai-dev flow verify` runs build, lint and test. A warning fails only if the project command fails on it |
| DOD-07 | native gate | `ai-dev flow next` refuses a phase with missing evidence (`core/scripts/workflow.py`; `test_native_workflow`) |
| MED-01 | native gate | Analyst and Architect both finish; a brief that carries the other assessment is refused (`core/scripts/guard.py`; `test_native_workflow`) |
| MED-02 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-03 | native instruction | `mediate-decisions`, Cross-check: one counter-argument per question is an instruction only; no check counts counter-arguments |
| MED-04 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-05 | native instruction | `mediate-decisions`, Rounds. `ai-dev flow round mediation` counts the mediation rounds of a run and refuses a round over `limits.mediation` (default 2, PD-010) with a recorded blocker (`core/scripts/workflow.py` `mediation_round`; `test_native_workflow`). It counts only when the orchestrator runs it before a round, so the limit stays an instruction |
| MED-06 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-07 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-08 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-09 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-10 | native instruction | `core/skills/mediate-decisions/SKILL.md` |
| MED-11 | superseded | The harness passes briefs; the skill asks for paths and the smallest brief |
| MED-12 | native gate | An open question stays in the specification and blocks the draft and approval gates |
| MED-13 | native gate | A specification takes effect only after the typed approval (`core/scripts/workflow.py`; `test_native_workflow`) |
| MED-14 | native gate | Approval is recorded only from a command that the user types; records are outside the project |
| GRILL-01 | native instruction | `mediate-decisions`, Rounds and Cross-check |
| GRILL-02 | native instruction | Required extension `grill-me`, installed with each project; `test_extension_skills` |
| GRILL-03 | native instruction | `mediate-decisions`, Rounds and Cross-check |
| GRILL-04 | native instruction | Required extension `grill-me`, installed with each project; `test_extension_skills` |
| DOM-01 | optional extension | `domain-modeling`; select it in `extensions`; `test_extension_skills` |
| DOM-02 | optional extension | `domain-modeling`; select it in `extensions`; `test_extension_skills` |
| DOM-03 | optional extension | `domain-modeling`; the three ADR gates are also in `mediate-decisions` |
| DOM-04 | optional extension | `domain-modeling`; select it in `extensions`; `test_extension_skills` |
| DOM-05 | optional extension | `domain-modeling`; select it in `extensions`; `test_extension_skills` |
| IFACE-01 | optional extension | `design-an-interface`; select it in `extensions`; `test_extension_skills` |
| IFACE-02 | optional extension | `design-an-interface`; select it in `extensions`; `test_extension_skills` |
| IFACE-03 | optional extension | `design-an-interface`; select it in `extensions`; `test_extension_skills` |
| IFACE-04 | optional extension | `design-an-interface`; select it in `extensions`; `test_extension_skills` |
| IFACE-05 | optional extension | `design-an-interface`; select it in `extensions`; `test_extension_skills` |
| RES-01 | native instruction | `checkpoint-run` |
| RES-02 | native instruction | `checkpoint-run`; `ai-dev flow block` records the blocker |
| RES-03 | superseded | The harness owns sessions and context budgets |
| RES-04 | native gate | `/v2-resume` restores phase, counters and roles from disk and checks branch and base (`core/scripts/workflow.py`; `test_native_workflow`) |
| RES-05 | superseded | The harness owns sessions and context budgets |
| RES-06 | native instruction | `checkpoint-run`; `ai-dev flow block` records the blocker |
| RES-07 | native gate | `limits.mediation` in `ai-dev flow round mediation` |
| REV-01 | native instruction | `core/skills/review-change/SKILL.md`; `ai-dev flow diff` includes untracked files |
| REV-02 | superseded | One independent reviewer covers both axes; independence from the implementer stays |
| REV-03 | native instruction | `core/skills/review-change/SKILL.md`; `ai-dev flow diff` includes untracked files |
| REV-04 | native instruction | `core/skills/review-change/SKILL.md`; `ai-dev flow diff` includes untracked files |
| REV-05 | native instruction | `review-change` |
| REV-06 | native instruction | `core/skills/review-change/SKILL.md`; `ai-dev flow diff` includes untracked files |
| REV-07 | native instruction | `core/skills/review-change/SKILL.md`; `ai-dev flow diff` includes untracked files |
| REV-08 | native instruction | `review-change` |
| REV-09 | native gate | The reviewer has no edit tool and cannot write (`core/scripts/guard.py`; `test_native_workflow`) |
| REV-10 | native gate | `runtime.delivery_errors` with open findings; `ReviewAndLimitTest` |
| REV-11 | native gate | `runtime.delivery_errors` with open findings; `ReviewAndLimitTest` |
| REV-12 | native instruction | `review-change` |
| REV-13 | native gate | Full review first, then delta; open findings stay open (`core/scripts/workflow.py`; `test_native_workflow`) |
| REV-14 | native gate | A content snapshot binds review and verification; a change voids them |
| REV-15 | native gate | `runtime.delivery_errors` with open findings; `ReviewAndLimitTest` |
| REV-16 | native gate | `limits.review_fix` and `limits.polish`; `ReviewAndLimitTest` |
| REV-17 | native instruction | `review-change` |
| REV-18 | native instruction | `review-change` |
| REV-19 | native gate | `runtime.delivery_errors` with open findings; `ReviewAndLimitTest` |
| REV-20 | native gate | `limits.review_fix` and `limits.polish`; `ReviewAndLimitTest` |
| REV-21 | native gate | The reviewer is a separate subagent whose result the hook records |
| GIT-01 | superseded | Commits are per delivery, not per epic. The orchestrator alone commits (`core/scripts/guard.py`; `test_native_workflow`) |
| GIT-02 | native gate | `flowpolicy.git_errors` allow list in `core/scripts/guard.py`; `test_native_workflow` |
| GIT-03 | native gate | `flowpolicy.git_errors` allow list in `core/scripts/guard.py`; `test_native_workflow` |
| GIT-04 | native instruction | `checkpoint-run` |
| GIT-05 | native instruction | `checkpoint-run` |
| CI-01 | native gate | `ai-dev flow ci` must read the committed revision before completion; `CiTest` |
| CI-02 | native gate | `ai-dev flow rerun` and `fix ci` with persisted limits; `CiTest` |
| CI-03 | native gate | `ai-dev flow rerun` and `fix ci` with persisted limits; `CiTest` |
| CI-04 | native gate | No run for the commit gives `report`, never success; `CiTest` |
| PR-01 | native gate | `gh pr create` needs `--draft` and a passed delivery gate (`core/scripts/guard.py`; `test_native_workflow`) |
| PR-02 | native gate | `ai-dev flow deliver` writes `.ai-dev-state/pr-body.md` from recorded facts |
| PR-03 | native gate | Comments are read only inside the typed `/v2-pr-feedback` run |
| PR-04 | native instruction | `/v2-pr-feedback` reads comments with `gh pr view` and read-only `gh api` |
| PR-05 | native gate | Triage with `contradicts-standard` blocks until the typed exception; `OtherEntriesTest` |
| PR-06 | native gate | Replies only in a `pr-feedback` run; no thread resolution is allowed (`core/scripts/guard.py`; `test_native_workflow`) |
| PR-07 | native gate | Merge and branch deletion are refused (`core/scripts/guard.py`; `test_native_workflow`) |
| TEST-01 | native gate | A failed run blocks edits until classified; B needs the typed exception `TEST-B` (`core/scripts/workflow.py`; `test_native_workflow`) |
| TEST-02 | native instruction | `implement-slice`, Existing test failures |
| TEST-03 | native gate | A failed run blocks edits until classified; B needs the typed exception `TEST-B` (`core/scripts/workflow.py`; `test_native_workflow`) |
| TEST-04 | native instruction | `implement-slice`, Existing test failures |
| ROLE-01 | native instruction | `core/skills/specify-change/SKILL.md` |
| ROLE-02 | native instruction | `core/skills/specify-change/SKILL.md` |
| ROLE-03 | superseded | The analyst is read-only; limiting what it reads is not enforced |
| ROLE-04 | native instruction | `plan-slices` and `mediate-decisions` require a test strategy |
| ROLE-05 | native instruction | `defensive-assessment`; Security is a conditional role |
| ROLE-06 | native instruction | `mediate-decisions`: cost and risk questions belong to the user |
| ROLE-07 | native gate | Write paths per role (`core/scripts/guard.py`; `test_native_workflow`) |
| ROLE-08 | native gate | `/v2-bugfix` records a diagnosis and needs the typed approval before the fix |
| ROLE-09 | native gate | `/v2-bugfix` records a diagnosis and needs the typed approval before the fix |
| ROLE-10 | native gate | `/v2-task` entry; `TaskDeliveryTest` |
| ROLE-11 | native gate | The tester has no edit tool; `verify-acceptance` |
| ROLE-12 | native instruction | `prepare-test-infra` and `verify-acceptance`; `flow verify` also needs `testing.data` |
| ROLE-13 | native instruction | `verify-acceptance`: the user restarts services; agents cannot start them in a run |
| ROLE-14 | native gate | `ai-dev flow verify` refuses without `testing.data` synthetic or disposable |
| ROLE-15 | native gate | Approved by the maintainer (D3, G2). The hooks refuse role writes to `.claude/` and `.ai-dev/` (`core/scripts/guard.py`; `test_native_workflow`). Infra writes a settings change as a proposal and a person applies it (`prepare-test-infra`, instruction only). v1 `/infra` is unchanged |
| ROLE-16 | native gate | Write paths per role (`core/scripts/guard.py`; `test_native_workflow`) |
| STE-01 | native instruction | `core/skills/controlled-writing/SKILL.md` |
| STE-02 | optional extension | `controlled-writing-flags`; `test_extension_skills.SteFlagsTest` |
| STE-03 | optional extension | `controlled-writing-flags`; `test_extension_skills.SteFlagsTest` |
| STE-04 | optional extension | `controlled-writing-flags`; `test_extension_skills.SteFlagsTest` |
| STE-05 | native instruction | `core/skills/controlled-writing/SKILL.md` |
| LOOP-01 | optional extension | `loop-me`; `/v2-spec` covers specification sessions natively |
| MIG-01 | native gate | `ai-dev migrate` with dry run and backup; `test_cli` |
| MIG-02 | native gate | `ai-dev migrate` with dry run and backup; `test_cli` |
| MIG-03 | native gate | `ai-dev migrate` with dry run and backup; `test_cli` |
| API-01 | optional extension | `local-api-client`; `test_extension_api` |
| API-02 | optional extension | `local-api-client`; `test_extension_api` |
| API-03 | optional extension | `local-api-client`; `test_extension_api` |
| API-04 | optional extension | `local-api-client`; `test_extension_api` |
| API-05 | optional extension | `local-api-client`; `test_extension_api` |
| API-06 | optional extension | `local-api-client`; `test_extension_api` |
| API-07 | optional extension | `local-api-client`; `test_extension_api` |
| API-08 | optional extension | `local-api-client`; `test_extension_api` |
| API-09 | optional extension | `local-api-client`; `test_extension_api` |
| API-10 | optional extension | `local-api-client`; `test_extension_api` |
| API-11 | optional extension | `local-api-client`; `test_extension_api` |
| API-12 | optional extension | `local-api-client`; `test_extension_api` |
| API-13 | optional extension | `local-api-client`; `test_extension_api` |
| EF-01 | optional extension | `ef-migrations` (D4, DA-042); `test_extension_skills.EfMigrationsTest`. Difference from v1: a person generates each migration outside the run and updates the developer database; `ai-dev flow verify` checks for model changes without a migration and applies the migrations to a disposable SQLite file. No role runs `dotnet ef`. Evidence at ce0d46e, kind D, .NET SDK 10.0.401 and `dotnet-ef` 10.0.16, through `ai-dev flow verify` ([evidence.md](evidence.md) E1–E4): pass; refusal of a model change with no migration (exit 3, no migration made); refusal without `testing.data`; `dotnet` refused in the role shell. A Claude Code session did not run it (headless permission) |
| HUM-01 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-02 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-03 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-04 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-05 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-06 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-07 | optional extension | `humanizer`; `test_extension_humanizer` |
| HUM-08 | optional extension | `humanizer`; `test_extension_humanizer` |
| USE-01 | native gate | `ai-dev flow usage` (`adapters/claude_usage.py`); unknown stays unknown |
| USE-02 | v1 only | Approved by the maintainer (D5, G2): token comparison stays internal, with no native command. `core/scripts/usage.py` keeps the comparison for maintainers; the v1 report `scripts/usage-report.ps1` is unchanged |
| LIC-01 | native gate | Extension `LICENSE` files travel with the rendered files; `test_extension_skills` |
