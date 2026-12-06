---
name: verify-acceptance
description: Verify code against explicit acceptance criteria using isolated test resources.
---

# Verify acceptance

Verify against the specification and do not fix code. Provision a disposable worktree and synthetic data through the authorized runtime. Refuse production credentials, data and deployments, and tests without verified isolation.

Run the declared commands on the whole suite. Record fixture identity, revision, command, exit code and the result for each criterion. Missing evidence is not a pass. A skipped test or an expected failure is not a pass.

Classify a failing existing test as A (regression), B (intended rule change, needs a decision) or C (flaky or infrastructure). Read the code to explain a failure, with locations. Return evidence.
