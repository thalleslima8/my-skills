# Provider adapters

Adapters render provider views from the portable core. Hand-written provider
content is limited to mapping and safety integration, not procedure text.
A generated view is not an enforced runtime boundary. Do not enable
unattended execution where a provider cannot enforce the required limits.

## Shipped profiles

- Claude Code: `.claude/agents/v2-*.md`. Its runtime receives a read-only tool
  allowlist. See [Claude Code subagents](https://code.claude.com/docs/en/sub-agents).
- GitHub Copilot: `.github/agents/v2-*.agent.md`. Its runtime receives the
  read/search allowlist. See [Copilot custom agents](https://docs.github.com/en/copilot/reference/custom-agents-configuration).
- One shared generated tree of `.claude/skills/v2-*/SKILL.md` avoids duplicate
  procedures when both adapters are installed. See [Agent Skills](https://agentskills.io/specification)
  and [Copilot agent skills](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills).

The generated profiles can analyze and propose work, not edit, test, sign or
merge. Native orchestration is not implied by generating profiles. An external
trusted host must connect the broker to scoped write and isolated test
handlers before using unattended implementation. No such provider host is
included in this draft. Do not expand the allowlists simply to make a demo pass.
