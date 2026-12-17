# Phase 2 proposal: contracts for E12, E13 and E15

Status: PROPOSAL. Nothing here is implemented. The maintainer must decide the
items in the last section before architectural changes start. Claude Code
capabilities named here must be verified against the installed version first.

## Trust boundaries

1. Model sessions are untrusted. Their output is a proposal.
2. The trusted host owns writes, test execution, run state and approvals.
3. The isolated runner executes project code, which is untrusted too.
4. The maintainer is the only source of approvals and merge.

## E12: parity audit

Deliverable `docs/v2/parity.md` with the six columns of the work order. One row
per obligation, with the legacy file and heading as source. Status values:
`missing`, `partial`, `equivalent-unverified`, `verified`, `scope-change-approved`.
Order: execution skill, code review, agents, commands, remaining skills and
scripts. No runtime change. It can start now and informs E13 and E14.

## E13: Claude Code integration

| Option | How | For | Against |
|---|---|---|---|
| A. Local MCP server as broker | The host runs as an MCP server; native subagents get read tools plus narrow broker tools | Keeps the native session and subscription; typed operations | The main session keeps its own tools unless project settings and hooks deny them; role identity per subagent must be verified |
| B. External orchestrator with the Claude Agent SDK | A host process starts one session per role | The host controls tools, context and identity | New dependency; authentication and cost model differ; the entry point is not a plain slash command |
| C. Permission rules and hooks only | Native tools stay on; hooks filter them | Smallest change | Not a security boundary for shell or tests; conflicts with the no prompt-only security rule |

Recommendation: prototype A first, with a bypass test as the exit criterion:
a session must not be able to write or execute outside the broker. If that
fails, use B.

Test isolation options: a disposable container with no network and no
credentials (recommended; needs Docker or an equivalent), a disposable VM, or
a hosted CI job. Without a verified runner, test execution stays disabled.

Proposed operations, all host-validated: `run.start`, `run.resume`,
`stage.next`, `stage.submit`, `edit.propose(path, expected_digest, content)`,
`test.run(fixture_id)`, `evidence.read`, `approval.request`. No operation
accepts a command line. Evidence binds to a tree digest of the validated
content, including uncommitted files, not only to a commit.

Approvals: the current HMAC check needs a key the model cannot read. A key in
the same user account does not meet that. Options: signature with a key that
needs a human action (for example a hardware-backed or passphrase SSH key), or
approval through the GitHub review API read by the host.

## E15: packages and versions

Proposed project files (draft shape, not yet a schema):

```json
{"format": 1, "framework": "2.1.0", "adapters": ["claude-code"]}
```

`.ai-dev/config.json` holds user intent. `.ai-dev/lock.json` holds the resolved
version, source URL, commit, archive SHA-256 and the managed file digests that
`manifest.json` holds today, with a controlled migration from that manifest.

| Option | Install and resolution | For | Against |
|---|---|---|---|
| A. Git tags and a local cache (recommended) | Fetch a tag, pin commit and digest, cache by digest | Standard library plus Git | The CLI gains network access |
| B. Python package index | `pipx` or `uv` | Familiar installer | One global version unless each project runs its own environment |
| C. Release archives | Download and verify SHA-256 | No Git needed | Release publishing becomes a dependency |

## Order and acceptance

1. E12 audit. 2. E15 config and lock schemas, published for ai-starter-kit #1,
with regressions for two projects on different versions. 3. E13 prototype of
option A with allowed edit, denied edit, bypass, isolated context, resume and
stale-evidence tests. 4. E14 after E12 and E13.

## Decisions requiring maintainer approval

1. E13 integration: A, B or C.
2. Test isolation runner, and whether Docker is an accepted prerequisite.
3. Approval authentication method.
4. E15 distribution, and permission for the CLI to use the network.
