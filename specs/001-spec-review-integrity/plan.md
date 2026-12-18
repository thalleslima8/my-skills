# Implementation handoff

Start with spec.md and evidence.md. Read AGENTS.md, specs/README.md, the approved requirements and docs/v2/backlog.md. Confirm the installed release and branch. This is a draft for independent review. No implementation or release approval was recorded.

1. Reproduce F-01 to F-03 with disposable Git projects at the pinned baseline. Capture red tests first. Compare new and attached drafts.
2. Isolate F-04 with a synthetic native request. Compare foreground and background delivery where available. Record only event names, role, phase, return codes and whether a result arrived. Check last_assistant_message separately from caller delivery. Do not assume a tool denial.
3. Define valid outcomes and reviewed inputs. Update the engine, CLI and canonical instructions together. Keep successful retries and rejected attempts distinct. Document safe recovery if legacy state cannot be reused.
4. Add mediation checks, attachment guidance and negative tests. Generate adapter outputs through the renderer. Run the relevant suites on Windows and Linux and repeat the native scenario.
5. Obtain independent review. Report unresolved risks and evidence limits. Keep merge and publication separate.

If this defect prevents the framework from reviewing its own fix, report the blocker to the maintainer. Do not manufacture gate evidence.
