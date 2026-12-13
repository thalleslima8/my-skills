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
