---
name: verify-acceptance
description: Verify code against explicit acceptance criteria using isolated test resources.
---

# Verify acceptance

Verify against the specification and do not fix code. Use synthetic or disposable data only. Refuse production credentials, data and deployments, and tests without verified isolation.

Before any test, make sure that each long-running local service (backend or frontend server) started from the current revision and after the last source change. Ask the user to restart a service that did not, even if it looks up. Report the criterion as blocked while a needed service is stale.

Run the declared commands on the whole suite. Record fixture identity, revision, command, exit code and the result for each criterion. Missing evidence is not a pass. A skipped test or an expected failure is not a pass.

Classify a failing existing test as A (regression), B (intended rule change, needs a decision) or C (flaky or infrastructure). Read the code to explain a failure, with locations. Return evidence.
