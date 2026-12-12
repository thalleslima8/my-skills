"""Render portable role and skill assets; no mutable provider instructions."""
from __future__ import annotations

import json
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
PROVIDERS = ("claude-code", "github-copilot")
AGENTS = ("orchestrator", "analyst", "architect", "developer", "tester",
          "infra", "security", "reviewer")
MARKER = "<!-- Generated from the my-skills core. Do not edit. -->"


def _roles(core):
    roles = {}
    for path in sorted((core / "agents").glob("*.json")):
        role = json.loads(path.read_text(encoding="utf-8"))
        if path.stem != role["id"] or path.stem not in AGENTS or role["version"] != 1:
            raise ValueError("invalid role identity")
        roles[path.stem] = role
    if set(roles) != set(AGENTS):
        raise ValueError("expected eight role contracts")
    return roles


def _portable_skills(core):
    result = {}
    for path in sorted((core / "skills").glob("*/SKILL.md")):
        name = path.parent.name
        text = path.read_text(encoding="utf-8")
        import re
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 61:
            raise ValueError("invalid skill name")
        prefix = f"---\nname: {name}\n"
        if not text.startswith(prefix):
            raise ValueError("skill name must match its folder")
        shared = ".claude/skills/v2-" + name + "/SKILL.md"
        result[shared] = text.replace(prefix, f"---\nname: v2-{name}\n", 1).encode()
    return result


def _profile(role, provider, declared_caps):
    name = "v2-" + role["id"]
    header = (f"---\nname: {name}\ndescription: "
              f"{json.dumps(role['mission'], ensure_ascii=False)}\n")
    # Both providers deny write, shell and network to the generated profiles.
    # Never grant a tool that can escape the host-owned scope.
    if provider == "claude-code":
        header += "tools: Read, Grep, Glob\npermissionMode: default\n"
    elif provider == "github-copilot":
        header += 'tools: ["read", "search"]\ndisable-model-invocation: true\n'
    else:
        raise ValueError("unknown provider")
    skills = "\n".join(
        f"- `.claude/skills/v2-{skill}/SKILL.md`" for skill in role["skills"]
    )
    inputs = ", ".join(role["accepts"])
    outputs = ", ".join(role["produces"])
    caps = ", ".join(declared_caps)
    return (header + "---\n\n" + MARKER + "\n\n"
            f"# {role['id'].capitalize()}\n\n{role['mission']}\n\n"
            f"Inputs: {inputs}.\n\nOutputs: {outputs}.\n\n"
            f"Canonical host capabilities: {caps}.\n\n"
            "This profile is read-only. Return proposals and evidence to the host. "
            "Do not attempt writes, shell commands, test execution, approvals, or merge. "
            "An independently configured trusted host is required for runtime actions.\n\n"
            "Read the relevant procedure only when needed:\n" + skills + "\n").encode()


def render(providers, core=CORE):
    providers = sorted(set(providers))
    if not providers or set(providers) - set(PROVIDERS):
        raise ValueError("select a supported adapter")
    roles = _roles(core)
    policies = json.loads((core / "policies/roles.json").read_text(encoding="utf-8"))
    result = _portable_skills(core)
    for provider in providers:
        for name, role in roles.items():
            if any(f".claude/skills/v2-{s}/SKILL.md" not in result for s in role["skills"]):
                raise ValueError("role references an unknown skill")
            output = (f".claude/agents/v2-{name}.md" if provider == "claude-code"
                      else f".github/agents/v2-{name}.agent.md")
            result[output] = _profile(role, provider, policies["roles"][name])
    return result
