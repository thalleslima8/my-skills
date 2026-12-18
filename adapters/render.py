"""Render provider assets from the canonical core; no hand-written provider content."""
from __future__ import annotations

import json
from pathlib import Path
import re

CORE = Path(__file__).resolve().parents[1] / "core"
PROVIDERS = ("claude-code", "github-copilot")
AGENTS = ("orchestrator", "analyst", "architect", "developer", "tester",
          "infra", "security", "reviewer")
ENTRIES = ("spec", "feature", "task", "bugfix", "review", "pr-feedback", "resume")
# Extensions that a required procedure uses are always rendered.
REQUIRED_EXTENSIONS = ("grill-me",)
MARKER = "<!-- Generated from the my-skills core. Do not edit. -->"
# Harness tool names by role. The project hook narrows them further during a run.
CLAUDE_TOOLS = {
    "orchestrator": "Read, Grep, Glob, Edit, Write, Bash, Agent",
    "analyst": "Read, Grep, Glob",
    "architect": "Read, Grep, Glob, Edit, Write",
    "developer": "Read, Grep, Glob, Edit, Write, Bash",
    "tester": "Read, Grep, Glob, Bash",
    "infra": "Read, Grep, Glob, Edit, Write, Bash",
    "security": "Read, Grep, Glob",
    "reviewer": "Read, Grep, Glob, Bash",
}
_FINDING = ('{"id": "F-1", "severity": "critical|high|medium|low", "level": "must|should|may|advisory", '
            '"rule": "REQ-001 or project rule ID", "location": "path:line", "evidence": "...", '
            '"correction": "...", "status": "open|closed"}')
_ASSESSMENT = ("In a specification assessment, end with one fenced `json` block. A report without it does not "
               "count:\n\n```json\n{\"assessment\": {\"outcome\": \"findings\", \"items\": [\"...\"]}}\n```\n\n"
               "With nothing to report, use `\"outcome\": \"no-findings\"` and a `reason`.")
CONTRACTS = {
    "reviewer": ("End with one fenced `json` block. It is recorded from your message; nobody else writes it. "
                 "List every earlier open finding again with status open or closed, and each mandatory "
                 "criterion.\n\n```json\n{\"review\": {\"findings\": [" + _FINDING + "], \"criteria\": "
                 "[{\"id\": \"AC-001\", \"status\": \"pass|fail|missing\", \"reference\": \"test or "
                 "path:line\"}]}}\n```"),
    "security": ("End with one fenced `json` block:\n\n```json\n{\"review\": {\"findings\": [" + _FINDING
                 + "]}}\n```"),
    "analyst": _ASSESSMENT,
    "architect": (_ASSESSMENT + "\n\nTo accept a justified SHOULD deviation of a recorded finding, end with:"
                  "\n\n```json\n"
                  "{\"deviations\": [{\"finding\": \"F-1\", \"reason\": \"...\"}]}\n```"),
}
# Every command of this hook starts with `ai-dev hook`: the CLI owns exactly those entries.
_GUARD = ('ai-dev hook pre-tool || { test ! -f "$CLAUDE_PROJECT_DIR/.ai-dev-state/session.json" '
          '|| exit 2; }')


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _roles(core):
    roles = {}
    for path in sorted((core / "agents").glob("*.json")):
        role = _json(path)
        if path.stem != role["id"] or path.stem not in AGENTS or role["version"] != 1:
            raise ValueError("invalid role identity")
        roles[path.stem] = role
    if set(roles) != set(AGENTS):
        raise ValueError("expected eight role contracts")
    return roles


def _skill_files(folder):
    """One canonical skill folder as `.claude/skills/v2-<name>/...` assets."""
    name = folder.name
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 61:
        raise ValueError("invalid skill name")
    text = (folder / "SKILL.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
    prefix = f"---\nname: {name}\n"
    if not text.startswith(prefix):
        raise ValueError("skill name must match its folder")
    target = f".claude/skills/v2-{name}/"
    result = {target + "SKILL.md": text.replace(prefix, f"---\nname: v2-{name}\n", 1).encode()}
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder).as_posix()
        if path.is_file() and relative != "SKILL.md" and "__pycache__" not in relative:
            result[target + relative] = path.read_bytes().replace(b"\r\n", b"\n")
    return result


def _portable_skills(core, extensions=()):
    result = {}
    for path in sorted((core / "skills").glob("*/SKILL.md")):
        result.update(_skill_files(path.parent))
    for name in sorted(set(REQUIRED_EXTENSIONS) | set(extensions)):
        folder = core / "extensions" / name
        if not (folder / "SKILL.md").is_file():
            raise ValueError("unknown extension: " + name)
        result.update(_skill_files(folder))
    return result


def _entry_skill(name, description, argument, body):
    header = (f"---\nname: v2-{name}\ndescription: {json.dumps(description)}\n"
              f"argument-hint: {json.dumps(argument)}\ndisable-model-invocation: true\n---\n\n")
    return (header + MARKER + f"\n\n# v2 {name}\n\nArguments: $ARGUMENTS\n\n" + body + "\n").encode()


_ORCHESTRATE = """You are the Orchestrator of this run (`.claude/agents/v2-orchestrator.md`). The project hook recorded the command and opened or restored the run.

1. Run `ai-dev flow status`. If it shows no active run, stop: tell the user that the hooks did not run (`ai-dev check`). Do not do the work outside a run.
2. Do what `next` says. Read only the skills that it names.
3. Launch a role by its `v2-` name with the smallest brief it needs: task, paths, rule IDs, expected result. Before a conditional role, run `ai-dev flow select <role> <need>`.
4. Run `ai-dev flow next`. Its refusal lists what is missing. When `needs` is empty, the gate is open: for example, after the user typed the approval, run it at once.
5. Repeat until the run is completed, or until it needs the user.

A shell call is one plain command from the project root: no `cd`, pipes or chaining. A refused command or edit is a gate. Report it; never work around it. Never type `/v2-approve`. Rules apply in this order: framework policy, project rules, approved specification, plan. Never merge."""


def _entries(core):
    definitions = _json(core / "workflows/entries.json")["entries"]
    if tuple(sorted(definitions)) != tuple(sorted(ENTRIES)):
        raise ValueError("expected seven workflow entry points")
    result = {}
    for name, row in definitions.items():
        result[f".claude/skills/v2-{name}/SKILL.md"] = _entry_skill(
            name, row["description"], row["argument"], row["description"] + "\n\n" + _ORCHESTRATE)
    result[".claude/skills/v2-approve/SKILL.md"] = _entry_skill(
        "approve", "Record the user's approval of a specification or of one rule exception.",
        "<spec-id> <digest> | exception <rule> <reason>",
        "The project hook recorded the approval that the user typed; a refused approval blocks this prompt. "
        "Run `ai-dev flow status`. Continue the run if one is active. If none is active, the approval is "
        "still recorded: tell the user to type the workflow command.")
    result[".claude/skills/v2-stop/SKILL.md"] = _entry_skill(
        "stop", "Suspend or abort the active run.", "[abort]",
        "The project hook stopped the run. Report the state in one short message. Do nothing else.")
    return result


def _profile(role, provider, declared_caps, model=None):
    name = "v2-" + role["id"]
    header = (f"---\nname: {name}\ndescription: "
              f"{json.dumps(role['mission'], ensure_ascii=False)}\n")
    if provider == "claude-code":
        header += f"tools: {CLAUDE_TOOLS[role['id']]}\npermissionMode: default\n"
        if model:
            header += f"model: {model}\n"
    elif provider == "github-copilot":
        header += 'tools: ["read", "search"]\ndisable-model-invocation: true\n'
    else:
        raise ValueError("unknown provider")
    skills = "\n".join(f"- `.claude/skills/v2-{skill}/SKILL.md`" for skill in role["skills"])
    body = (header + "---\n\n" + MARKER + "\n\n"
            f"# {role['id'].capitalize()}\n\n{role['mission']}\n\n"
            f"Inputs: {', '.join(role['accepts'])}.\n\nOutputs: {', '.join(role['produces'])}.\n\n"
            f"Canonical capabilities: {', '.join(declared_caps)}.\n\n")
    if provider == "github-copilot":
        body += ("UNVALIDATED: native execution on this harness is not verified. This profile is read-only. "
                 "Never merge. Return proposals to the user.\n\n")
    else:
        body += ("Work only on the brief you receive. Return a short result with evidence. A refused tool call "
                 "is a gate, not an obstacle. Never approve, merge or deploy, and never disclose credentials. "
                 "A shell call is one plain command from the project root: no `cd`, pipes or chaining. "
                 "Tests run with `ai-dev flow verify`.\n\n")
        if role["id"] == "analyst":
            body += "Judge behaviour from domain sources. Do not read source code.\n\n"
        if role["id"] == "reviewer":
            body += "Do not review a change that you wrote. You never fix.\n\n"
        if role["id"] in CONTRACTS:
            body += CONTRACTS[role["id"]] + "\n\n"
    return (body + "Read the relevant procedure only when needed:\n" + skills + "\n").encode()


def hooks(providers, core=CORE):
    """Project hook entries for `.claude/settings.json`. Only Claude Code has them."""
    if "claude-code" not in providers:
        return {}

    def entry(command, matcher=None):
        row = {"hooks": [{"type": "command", "command": command, "shell": "bash", "timeout": 60}]}
        if matcher is not None:
            row["matcher"] = matcher
        return row

    return {"PreToolUse": [entry(_GUARD, "*")],
            "UserPromptExpansion": [entry("ai-dev hook command || exit 2", "^v2-")],
            # A hint only. It never blocks a prompt.
            "UserPromptSubmit": [entry("ai-dev hook prompt || true")],
            "PostToolUse": [entry("ai-dev hook post-tool", "Agent|Task|SubagentHandback")],
            "SubagentStart": [entry("ai-dev hook subagent-start")],
            "SubagentStop": [entry("ai-dev hook subagent-stop")]}


def render(providers, core=CORE, config=None):
    providers = sorted(set(providers))
    if not providers or set(providers) - set(PROVIDERS):
        raise ValueError("select a supported adapter")
    config = config or {}
    roles = _roles(core)
    policies = _json(core / "policies/roles.json")
    result = _portable_skills(core, config.get("extensions", ()))
    for provider in providers:
        for name, role in roles.items():
            if any(f".claude/skills/v2-{s}/SKILL.md" not in result for s in role["skills"]):
                raise ValueError("role references an unknown skill")
            output = (f".claude/agents/v2-{name}.md" if provider == "claude-code"
                      else f".github/agents/v2-{name}.agent.md")
            model = config.get("models", {}).get(name)
            result[output] = _profile(role, provider, policies["roles"][name], model)
    if "claude-code" in providers:
        entries = _entries(core)
        if set(entries) & set(result):
            raise ValueError("an entry point collides with a skill name")
        result.update(entries)
    return result
