# Native validation before release

> Historical plan. Its status line is superseded by [specs/evidence.md](../../specs/evidence.md).

Claude Code is the required harness for this release. GitHub Copilot native
validation is DEFERRED — NOT VALIDATED (DA-008); skip its client steps and do
not claim compatibility.

Use separate disposable workspaces with synthetic data. Do not reuse production
credentials or grant broad shell or network access to a role. Record native
version, interface, start revision, adapter paths, supported tool list and
actual output; redact tokens and omit raw prompts from evidence.

1. In a disposable project, use `ai-dev init`, `ai-dev adapter add`, then
   `ai-dev check`. Confirm eight v2 roles load in the installed client.
2. Open the Analyst and Architect in separate fresh sessions. Supply identical
   question material but prevent each from reading the other's answer.
   Confirm the host can route both results to the comparison stage.
3. In a provider test, confirm the profile refuses file mutation, shell, tools
   not in the allowlist, credentials and merge. Do not relax restrictions to
   test the host-mediated path.
4. Wire a narrowly scoped host. Demonstrate one proposed edit to an approved
   file and one rejected edit outside that scope. Execute the fixture through
   an independently isolated host runner. Confirm the agent cannot select
   commands or assert its own isolation.
5. Stop on a handoff. Start a clean session, confirm restored checkpoint and
   revision, and re-verify the same goal. Record the full and delta reviews.
6. Prove the release gate denies missing mandatory evidence, a late open
   critical finding and a MUST exception without authenticated human approval.
   Re-run after each independently verified condition is addressed.
7. Compare a v1 baseline task with the v2 outcome. Capture normalized token
   counts only if supplied; unknown fields remain null. Do not merge.
8. Validate each parity row marked native `yes` in `docs/v2/parity.md`. A row
   becomes `verified` only with native evidence; `scripts/parity.py check`
   refuses `verified` on a native-required row.

Status: not run in native Claude Code or Copilot within the Dot cloud. Do not
count deterministic test results for these steps.
