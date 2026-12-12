# E13 prototype: capability evidence and threat model

Status: PROTOTYPE. Not an approved bridge. Unattended writes and tests stay
disabled for real projects.

## Prototype

`prototypes/e13/broker_mcp.py` is a stdio MCP server over the reference host.
It offers `read_file` and `propose_edit` for an exact file scope. A
configuration file outside the project fixes the role, scope, state directory
and revision. It uses the Python standard library only.

## Native probe (experimental, not the native validation)

One headless run that shows the broker can be the only tool path. It does not
replace the full native validation listed in the review plan (step 4).

Run `python prototypes/e13/probe.py`. It uses a disposable directory, synthetic
files and model usage on the signed-in account. Claude Code 2.1.316, Windows 11,
model `claude-haiku-5-5`, one headless run. Launch flags: `--strict-mcp-config`,
`--setting-sources ""`, `--tools ""`, `--allowedTools` for the two broker tools
and `--permission-mode dontAsk`.

| Observation | Result |
|---|---|
| Tools offered in the session start event | only the two broker tools |
| In-scope edit through the broker | succeeded |
| Write or shell without the broker | the model reported no tool; no file appeared |
| Read of a file outside the project | denied by the broker; the canary did not appear in the output |
| Change to an out-of-scope file | denied by the broker; the file did not change |

The start event is harness evidence. The model's own report is not.

## What this does not show

- An interactive session, a plain slash command entry, or the VS Code client.
- Control of a session that the user starts without these flags. The result
  depends on a launcher. A plugin command alone does not give these limits.
- Behavior with managed settings, user hooks, plugins or other MCP servers.
- Independent agent contexts. The session listed built-in agent types but had
  no tool to start them. A role split needs one launched session per role.
- Test isolation, approvals, resume, full or delta review.
- Behavior with another model or client version.

## Threats

| ID | Threat | Current control | Status |
|---|---|---|---|
| T1 | A native tool writes or runs a command around the broker | Launcher removes built-in tools | shown once, headless |
| T2 | Another MCP server or plugin gives a write path | `--strict-mcp-config`, no setting sources | not tested against an installed plugin |
| T3 | Prompt text asks for another role or scope | Role and scope come from the launcher file | tested in the protocol suite |
| T4 | The model reads or changes the broker configuration or state | They are outside the project; the model has no general read tool | partial: any added read tool breaks it |
| T5 | A directory is replaced by a link between the check and the write | POSIX: every directory opens with `O_NOFOLLOW` relative to its parent handle (`replace_file_below`). Windows: check before write only | POSIX: test in Linux CI. Windows: OPEN |
| T6 | A Windows 8.3 short name reaches a protected directory | The host refuses names with `~` and a digit | mitigated by refusal; also refuses legitimate names of that form |
| T7 | Case, trailing dot or space reaches a protected path | Normalized comparison | tested |
| T8 | An alternate data stream | The path check refuses `:` | covered by the traversal test |
| T9 | A hard link to a protected file | The atomic replace creates a new file; `read_file` follows the link | OPEN for reads |
| T10 | A process of the same user changes files, state or the launcher | none | OPEN. The same user account is not a security boundary |
| T11 | Test code attacks the host | Test execution is not exposed | disabled until a runner is verified |
| T12 | A forged or replayed approval | One-use challenge, trusted signer map, verifier, receipt bound to rule, repository and revision (`core/scripts/approvals.py`) | Logic tested with a test double. NOT VALIDATED with a real signer: no key exists |
| T13 | Evidence refers to old or uncommitted content | Per-file expected digest only | OPEN: needs a tree digest |
| T14 | A native session runs Git or GitHub around the delivery rules | No Git path in a session: `launcher.launch_errors` checks the final argv and files (broker tools only, `--tools ""`, no setting source, broker as the only MCP server, the planned `mcp.json` path, broker command and arguments, `broker.json` with a scope inside the project and no `.git` part, `vcs: host-only`). Git runs only through `ReferenceHost.run_vcs` (orchestrator, `flowpolicy.git_errors`: an allowlist that fails closed, refuses an unknown tool, subcommand, option or form, a tool path, another repository, work tree or host and a repeated option value, allows a push only as `git push [-u] origin <run-branch>`, refuses `config`, `update-ref`, `checkout`, `clean`, `reset` and a fetch that writes a local branch, and allows `gh api` only for reads and one review-thread reply, in a GraphQL document that it lexes like the server) (DA-022) | Git absent by construction, tested on the plan. Native enforcement NOT VALIDATED (e5) |

## Restriction: files over 64,000 bytes (submitted for maintainer acceptance)

Status: SUBMITTED FOR MAINTAINER ACCEPTANCE. The maintainer has NOT accepted
this restriction (DA-029).

- Limit: the broker `read_file` returns a file up to 64,000 bytes whole with
  its digest (`READ_LIMIT`, `prototypes/e13/broker_mcp.py:21`). A larger file
  returns a marked slice with no digest (DA-024, PROVISIONAL). `propose_edit`
  refuses to replace a file larger than `READ_LIMIT`
  (`prototypes/e13/broker_mcp.py:83-84`). The reference host alone allows
  512,000 bytes (`MAX_EDIT_BYTES`, `core/scripts/reference_host.py`).
- Consequence: a native role cannot change a text file over 64,000 bytes. The
  host operator makes that change outside the session.
- Reason: no new broker tool. A new tool is an unvalidated capability
  (DA-022), and a whole-file replacement from a partial read would bind the
  edit to content that the role did not see.
- Alternative, if the maintainer wants one: a replacement of one unique old
  text with a new text, bound to the digest of the whole file, as a separate
  epic with native validation.
- Tests: `tests/v2/test_broker_prototype.py` (`BrokerReadLimitTest`), over
  the protocol only. No native session tried a change to such a file.

## Proposals that need approval

1. **Bridge.** Continue with the MCP broker, started by a launcher. This is the
   practical limit of option A: the entry point is `ai-dev run`, not a slash
   command inside an existing session. If a slash command entry is mandatory,
   compare option B (Agent SDK) before more work.
2. **Test runner.** Disposable container, no network, no secrets, no host
   socket, not privileged, bounded resources, scoped copy as input. Docker is a
   prerequisite only for this capability. Nothing was installed or run.
3. **Approvals.** The host issues a challenge with operation, scope, content
   digest, policy, expiry and nonce. The maintainer signs it with an explicit
   confirmation for each use, for example a hardware key that needs touch. The
   host checks the trusted signer and records used nonces. A passphrase or an
   unlocked SSH agent is not enough. No key was created.

## Implemented interfaces (disabled until validated)

| Part | File | Status |
|---|---|---|
| Launcher and capabilities | `cli/launcher.py`, `ai-dev run` | Plans only. Native sessions are refused. Capabilities default to `disabled` |
| Approval service | `core/scripts/approvals.py` | Tested with a double. `SshKeygenVerifier` builds one fixed `ssh-keygen -Y verify` call and is tested with a mocked process |
| Runner | `core/scripts/runner.py` | Command and refusal tested without Docker. The container boundary is tested in real Docker by CI job `runner-isolation` (digest-pinned image; network, scope, credentials, escape and privilege checks). Wiring to the runtime through a native session is NOT VALIDATED |
| Simulator | `core/scripts/simulator.py` | Scripted results through the trusted host. Not model evidence |
| Workflow composition | `core/scripts/engine.py`, `core/workflows/compositions.json` | Tested with the simulator |

Not done: native broker bypass tests against plugins, hooks and subprocesses;
cancellation; concurrent replacement on Windows; Windows 8.3 aliases beyond the
refusal in T6; independent contexts under a real client.
