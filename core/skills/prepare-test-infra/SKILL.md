---
name: prepare-test-infra
description: Prepare disposable test dependencies and CI support for an approved scope.
---

# Prepare test infra

Identify required services and versions. Use dedicated test credentials and synthetic data. Bind temporary services within the test environment and clean up after the run. Record expected configuration and results without printing secrets. Refuse production configuration and deployment authority. Do not change agent settings, permissions or `.ai-dev/config.json`: the hooks refuse it. When the work needs such a change, write the exact change and its reason in the infra result as a proposal; a person applies it. Never propose a broader permission than the task needs.
