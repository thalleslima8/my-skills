# End-to-end feature

This example follows one feature, a CSV export of orders, from request to merge with release 2.0.1.

**How the example was checked.** The `ai-dev` commands, gates and refusals ran in a disposable project on
Windows with release 2.0.1. The harness events were sent to `ai-dev hook` as JSON. **No model ran.** The
role reports, the code and the specification text were written by hand. A real Claude Code session words
things differently. The `gh` steps and the merge did not run.

## Before you start

The project has [v2 installed](../getting-started.md) and committed, a test command, `testing.data` set,
and a remote with a default branch. The example test command is:

```json
"commands": {"build": null, "lint": null, "start": null,
             "test": {"argv": ["python", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."]}},
"testing": {"data": "synthetic"}
```

## 1. Specify

You type:

```text
/v2-spec Users can export their orders as CSV
```

The orchestrator does the work of each phase and calls `ai-dev`:

| Phase | What happens | Gate to leave the phase |
|---|---|---|
| assess | `ai-dev spec new order-export --full`. Analyst and Architect assess separately | Both reports count, and a specification exists |
| mediate | It compares the reports, writes `mediation.json`, runs `ai-dev flow compare` | A comparison of the two current reports |
| draft | It writes the specification and runs `ai-dev spec check 001-order-export` | No error and no open question |
| approval | It shows the specification and the approval line | Your approval |

The sections of `specs/001-order-export/spec.md` that matter:

```markdown
## Scope paths

- src/orders/**
- tests/test_export.py

## Requirements

- REQ-001 [MUST]: When a user exports orders, the system shall return CSV text with the header id,customer,total and one row for each order.
- REQ-002 [MUST]: If a customer name contains a comma, then the system shall quote the value.

## Acceptance

### AC-001 [MUST] (REQ-001)

Given no orders
When the user exports
Then the result is the header row only

### AC-002 [MUST] (REQ-002)

Given an order of the customer "Doe, Jane"
When the user exports
Then the customer value is quoted
```

A full specification also has Context, Objectives, Scope, Business rules, Dependencies, Constraints, Open
questions and Approval sections.

## 2. Approve (G1)

Read the specification. Then type the line that the run shows. In the checked run:

```text
/v2-approve 001-order-export be688bd326f6
```

The digest depends on the text of your specification. The run records the approval and completes. The record
[does not identify you](../governance.md#approval-records-and-human-identity).

## 3. Implement

```text
/v2-feature 001-order-export
```

The command is refused if the approval does not match the current specification.

### Plan

The Architect plans one slice and the run writes `plan.md` and `tasks.md`. A product write is refused in
this phase:

```text
my-skills v2: G1: no product change in the plan phase
```

### Implement

Before the first change, the orchestrator creates the run branch with `ai-dev flow branch`, which gives
`flow/<date>`. The Developer writes `src/orders/export.py`:

```python
import csv
import io


def export_orders(orders):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["id", "customer", "total"])
    for order in orders:
        writer.writerow([order["id"], order["customer"], f"{order['total']:.2f}"])
    return out.getvalue()
```

and `tests/test_export.py`:

```python
import unittest

from src.orders.export import export_orders


class ExportTest(unittest.TestCase):
    def test_empty_list_has_header_only(self):
        self.assertEqual(export_orders([]), "id,customer,total\n")

    def test_comma_in_name_is_quoted(self):
        rows = export_orders([{"id": 1, "customer": "Doe, Jane", "total": 5}])
        self.assertIn('1,"Doe, Jane",5.00', rows)
```

The hooks refused these calls during the phase:

| Call | Refusal |
|---|---|
| The orchestrator writes the product file | `product files are changed by v2-developer or v2-infra, not by the orchestrator` |
| The Developer writes `README.md` | `outside the approved scope paths: README.md` |
| `python -m unittest` in the shell | `only ai-dev, git and gh run during a run; tests run through 'ai-dev flow verify'` |

### Verify

The Tester reports, and the run executes the configured test command:

```bash
ai-dev flow verify
```

The result has `"passed": true` and `"exit_code": 0`.

### Review

The Reviewer gets the specification ID and `ai-dev flow diff`, and ends its report with a result like this:

```json
{"review": {"findings": [], "criteria": [
  {"id": "AC-001", "status": "pass", "reference": "tests/test_export.py:7"},
  {"id": "AC-002", "status": "pass", "reference": "tests/test_export.py:10"}]}}
```

With a blocking finding, the run returns to `implement` with `ai-dev flow fix review`. The default limit is
two correction rounds.

### Deliver

```bash
ai-dev flow deliver
```

The command writes `.ai-dev-state/pr-body.md`:

```markdown
## Scope

Specification `specs/001-order-export/spec.md`, baseline `be688bd326f6`.

## Requirements

- REQ-001 [MUST]: When a user exports orders, the system shall return CSV text with the header id,customer,total and one row for each order.
- REQ-002 [MUST]: If a customer name contains a comma, then the system shall quote the value.

## Tests

- `python -B -m unittest discover -s tests -t .` exit 0

## Acceptance evidence

- AC-001: pass (tests/test_export.py:7)
- AC-002: pass (tests/test_export.py:10)

## Open and deferred findings

- none

Merge needs explicit human authorization (G3).
```

Then the run commits the named files, pushes and opens a draft pull request:

```bash
git add src/orders/export.py tests/test_export.py specs/001-order-export
git commit -m "feat(orders): export orders as CSV"
git push -u origin flow/<date>
gh pr create --draft --title "Export orders as CSV" --body-file .ai-dev-state/pr-body.md
ai-dev flow ci
ai-dev flow next
```

The hooks also permit `git add -A` here. Named files are safer: see
[Security](../security.md#what-stays-permitted-during-a-run).

The checked project had no CI workflow, so `flow ci` returned:

```json
{"action": "continue", "reason": "no CI configured; local tests are the only validation", "source": "none"}
```

With CI, wait for the result of the committed revision. `flow next` then completes the run and sets the
specification to `Completed`. That change of `spec.md` is not yet committed. Commit and push it:

```bash
git add specs/001-order-export/spec.md
git commit -m "docs(specs): complete 001-order-export"
git push
```

## 4. Accept and merge (G3)

Review the pull request. Compare the change with the specification, read the classification of any failed
test and state any approved exception, because the body does not list it. Then you merge. No workflow merges.

## If it stops

| Situation | Action |
|---|---|
| You need to pause | `/v2-stop`, later `/v2-resume` |
| The review asks for more than the specification | Change the specification and approve the new digest (G2) |
| Review comments on the pull request | `/v2-pr-feedback 001-order-export` |
| A limit is reached | Read `ai-dev flow status`, then `/v2-stop abort` and start a new run |

See [Troubleshooting](../troubleshooting.md).
