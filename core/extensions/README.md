# Optional extensions

Extensions are skills that a project adds on request. The default adapters do not
render them, and no agent profile lists them, so they add nothing to a permanent
prompt. Each extension has a short `SKILL.md` and loads its `references/` files only
when a step needs them.

| Extension | Replaces (legacy, unchanged) | Verification |
|---|---|---|
| `local-api-client` | `plugins/workflow/skills/api` | `tests/v2/test_extension_api.py` |
| `humanizer` | `plugins/writing/skills/humanizer` | `tests/v2/test_extension_humanizer.py` |
| `grill-me`, `domain-modeling`, `design-an-interface`, `loop-me` | the same names in `plugins/workflow/skills` | `tests/v2/test_extension_skills.py` (text equal to legacy; round format checker) |
| `controlled-writing-flags` | `plugins/workflow/skills/ste-writing` (flags V1 to V12, pt-BR) | `tests/v2/test_extension_skills.py` (mechanical flags, changed-lines mode) |

`local-api-client` ships the legacy runner byte for byte (line endings aside). A test
fails if the two copies drift apart, and runs the whole legacy suite against the copy.
`humanizer` keeps the upstream MIT license and adds a checker for the facts and tells
that code can verify. Judgment about prose still needs a model and is not verified here.
