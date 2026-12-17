# my-skills repository guidance

- `core/` is canonical for version 2. Put procedures in skills, authority in
  policy, artifact shapes in schemas, and ordering in workflows. Use English
  and apply controlled technical wording.
- Generate provider files using the adapters. Do not edit generated
  copies. Keep permissions enforceable outside agent prompts.
- Treat `plugins/` and the marketplace as the compatible legacy surface.
  Keep existing commands and session files working.
- Read the applicable epic in `docs/v2/backlog.md` before an implementation.
  Preserve independent review and evidence for mandatory acceptance.
- Never merge on behalf of an agent. Use synthetic fixtures and disposable
  test environments. Do not commit secrets, transcripts or live customer data.
