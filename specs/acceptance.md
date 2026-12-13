# Acceptance scenarios (Gherkin)

Status: consolidated draft for G1. D = deterministic evidence; N = native Claude Code evidence. Scenarios may be split into individual tests; the listed checks are the acceptance outcomes. Evidence records exact revisions, environment, procedure, expected/observed result, pass/fail/blocked/not run and artifact. No BDD dependency is mandatory.

## AC-01

Requirements: REQ-001, REQ-002, REQ-003, REQ-007, REQ-008, REQ-047. Evidence: D.

```gherkin
Scenario: Acceptance 01
  Given a canonical core and configured adapter
  When the adapter is generated and inspected
  Then exactly eight roles and seven workflow entry points are present and generated assets derive from core; unvalidated support is disclosed
```

## AC-02

Requirements: REQ-004, REQ-005, REQ-006, REQ-009, REQ-010, REQ-011, REQ-012. Evidence: D+N.

```gherkin
Scenario: Acceptance 02
  Given a new feature request with conflicting specialist views
  When the specification workflow runs and approval is withheld, then supplied
  Then independent assessments, bounded mediation, EARS requirements, Gherkin criteria, rules and decisions are recorded; no product code changes before G1
```

## AC-03

Requirements: REQ-006, REQ-007, REQ-008, REQ-012, REQ-038, REQ-044. Evidence: D+N.

```gherkin
Scenario: Acceptance 03
  Given an approved feature spec
  When the feature workflow plans, implements, tests and reviews it
  Then scoped slices, appropriate roles, independent review and revision-bound PR evidence exist
```

## AC-04

Requirements: REQ-007, REQ-008, REQ-009, REQ-012, REQ-038, REQ-048, REQ-049, REQ-050. Evidence: D+N.

```gherkin
Scenario: Acceptance 04
  Given a simple task, reproducible bug, review request and explicitly requested PR feedback in separate fixtures
  When each matching workflow executes
  Then the task uses a reduced spec, bug is verified, review is read-only and feedback is triaged against rules before edits; unrequested feedback does not start
```

## AC-05

Requirements: REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-046. Evidence: D+N.

```gherkin
Scenario: Acceptance 05
  Given a mandatory failure, stale evidence, conflicting rules, a SHOULD deviation and an optional suggestion
  When delivery is evaluated with and without an eligible human exception
  Then mandatory failures block unless eligible and explicitly approved, deviations are recorded, optional suggestions do not block and lower layers cannot override mandatory rules
```

## AC-06

Requirements: REQ-018, REQ-019, REQ-020, REQ-021, REQ-022. Evidence: D+N.

```gherkin
Scenario: Acceptance 06
  Given a disposable project with configured harness permissions and test data
  When allowed and disallowed operations are attempted and a required safeguard is unavailable
  Then permitted work succeeds, enforced restrictions are demonstrated, unavailable safeguards block affected operations, production data and credentials remain protected; unsupported guarantees are disclosed
```

## AC-07

Requirements: REQ-039, REQ-040, REQ-041, REQ-042, REQ-043. Evidence: D+N.

```gherkin
Scenario: Acceptance 07
  Given a workflow with saved checkpoint and exhausted or near-exhausted counters
  When the session stops and resumes, and correction or infrastructure retry limits are reached
  Then state and counters survive; mandatory exhaustion records a blocker; evidence matches revision and simulated results are labelled
```

## AC-08

Requirements: REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029. Evidence: D+real HTTPS.

```gherkin
Scenario: Acceptance 08
  Given two disposable projects and an authorized immutable version source
  When the CLI initializes, checks, diagnoses, acquires, previews, upgrades and rolls back, including offline and tampered fixtures
  Then versions coexist, integrity failures and conflicts are refused, previews do not write, custom files survive and no automatic upgrade occurs
```

## AC-09

Requirements: REQ-023, REQ-024, REQ-025, REQ-031, REQ-032. Evidence: D+N.

```gherkin
Scenario: Acceptance 09
  Given an existing v1 Claude Code project including old and split instruction layouts
  When v2 migration is previewed, applied, repeated and rolled back, and a native workflow is executed
  Then user files and customizations survive, repeat is safe, framework-owned changes are reversible and v1 continuation remains available
```

## AC-10

Requirements: REQ-026, REQ-030, REQ-031, REQ-037. Evidence: D+N.

```gherkin
Scenario: Acceptance 10
  Given a new starter project at compatible pinned revisions
  When onboarding initializes v2 and starts a native workflow
  Then project artifacts and configuration work without duplicate framework logic
```

## AC-11

Requirements: REQ-033, REQ-034, REQ-035, REQ-036. Evidence: D+N where applicable.

```gherkin
Scenario: Acceptance 11
  Given the v1 obligation inventory and representative legacy tasks
  When the team reconciles each row and compares applicable behaviors and usage reports
  Then approved v2 behavior is covered, internal details have rationale, user-facing removals are submitted for approval and unknown telemetry is not invented
```

## AC-12

Requirements: REQ-014, REQ-043, REQ-044, REQ-045, REQ-047. Evidence: D+human.

```gherkin
Scenario: Acceptance 12
  Given final compatible revisions, CI results and a delivery report
  When an independent review and maintainer acceptance are performed
  Then mandatory scenarios have required evidence, limitations and skips are disclosed, CI is green and no merge occurs without G3
```

## Evidence and completion

Record positive, negative and boundary cases as relevant. Native tests demonstrate actual harness behavior, not simulated claims. Verify mandatory outcomes; a single test may support several requirements. Reconcile 180 historical rows as regression inventory under PD-016; do not require 180 native runs. Reopen a passed scenario only when relevant change invalidates evidence or a reproducible mandatory failure is found. No broker-specific bypass certification is required merely because old docs mention it; verify actual configured safeguards and disclose limits.
