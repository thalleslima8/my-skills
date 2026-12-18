# Evidence available before implementation

Baseline [my-skills v2.0.0](https://github.com/thalleslima8/my-skills/tree/00c294086c5c4eb9d7b27e21fcc6e68bb0620930). This record separates operator observations from static inspection. No new native run was performed for this draft.

## Operator report, anonymized

1. A full Draft passed spec check. The spec run entered assess without an attached folder.
2. Analyst and Architect each finished twice before attachment. Four times the caller saw “The subagent ended without delivering a report through SubagentHandback, so no report was delivered.”
3. The operator attached the existing folder. Status showed needs: [] in assess. Next advanced to mediate. That phase also showed needs: []. The operator stopped advancing. No approval or delivery was observed.
4. SendMessage was explicitly denied. No denial of SubagentHandback was observed. Raw hook input, local transcripts and persisted assessment values were unavailable to the independent reviewer. The report described Draft after transition; verify actual status because workflow.py attempts Refining.

## Static evidence at the release tag

- F-01 P1: [record_role](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L395-L410) accepts an empty fallback. [assess](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L807-L811) checks role keys in assessments and spec_id. It does not simply read roles_run. The actual messages in the incident remain unknown.
- F-02 P1: [mediate](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L812-L814) checks attachment only. No second next was attempted. No approval bypass is claimed.
- F-03 P1: [attach](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/workflow.py#L326-L337) retains prior assessments. The phase check does not compare their reviewed inputs.
- F-04 investigation: [guard](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/scripts/guard.py#L99-L127) denies unknown tools by default. Whether handback reached this hook is unproven. Distinguish transport, hook, parsing and orchestration.
- F-05 P2: [entry](https://github.com/thalleslima8/my-skills/blob/v2.0.0/core/workflows/entries.json#L10-L11) and assess guidance suggest creation only. The existing attach command worked.

## Future evidence

All AC-001 through AC-010 remain unverified. Record each case, revision, platform, harness version, test type, expected and actual outcomes, and sanitized evidence link. Separate simulated events, CI and real native results.
