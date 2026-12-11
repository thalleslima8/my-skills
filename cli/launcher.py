"""Plan the isolated launch of one role session. Native execution stays disabled.

The plan is data. It names the flags that the capability probe observed
(docs/v2/e13-threat-model.md). Nothing here starts a model session.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

from cli import distribution

CAPABILITIES = ("native-broker", "docker-runner", "approval-signing")
BROKER_TOOLS = ("mcp__broker__read_file", "mcp__broker__propose_edit")


def capabilities():
    """Every capability is disabled until the user enables it in a file the model cannot reach."""
    path = distribution.home() / "capabilities.json"
    document = distribution._read_json(path, {})
    unknown = set(document) - set(CAPABILITIES)
    if unknown or any(v not in {"enabled", "disabled"} for v in document.values()):
        raise ValueError("invalid capabilities file: " + str(path))
    return {name: document.get(name, "disabled") for name in CAPABILITIES}


def launch_plan(*, role, project, state_dir, revision, scope, broker_script):
    """Return the argv and the files of a role session. The caller decides whether to run it."""
    if Path(state_dir).resolve().is_relative_to(Path(project).resolve()):
        raise ValueError("keep launcher state outside the project")
    if not scope or any(not isinstance(p, str) for p in scope):
        raise ValueError("a launch needs an explicit file scope")
    broker = {"project": str(project), "state": str(state_dir), "revision": revision,
              "role": role, "scope": sorted(scope)}
    mcp = {"mcpServers": {"broker": {"command": sys.executable,
                                     "args": [str(broker_script), str(Path(state_dir) / "broker.json")]}}}
    claude = shutil.which("claude")
    argv = [claude or "claude", "-p", "--output-format", "stream-json", "--verbose",
            "--mcp-config", str(Path(state_dir) / "mcp.json"), "--strict-mcp-config",
            "--setting-sources", "", "--tools", "", "--allowedTools", ",".join(BROKER_TOOLS),
            "--permission-mode", "dontAsk", "--no-session-persistence"]
    plan = {"argv": argv, "cwd": str(project), "claude_found": bool(claude),
            "state_dir": str(state_dir), "broker_script": str(broker_script),
            "files": {"broker.json": json.dumps(broker, indent=2), "mcp.json": json.dumps(mcp, indent=2)},
            "one_session_per_role": True, "bypass_flags": [], "vcs": "host-only"}
    errors = launch_errors(plan)
    if errors:
        raise ValueError("launch plan refused: " + "; ".join(errors))
    return plan


# Every flag of a launch, with the value it must have (None: a flag with no value; any: a free value).
ANY = object()
LAUNCH_FLAGS = {"-p": None, "--output-format": ANY, "--verbose": None, "--mcp-config": ANY,
                "--strict-mcp-config": None, "--setting-sources": "", "--tools": "",
                "--allowedTools": ANY, "--permission-mode": "dontAsk", "--no-session-persistence": None}


def launch_errors(plan):
    """Check the final plan, not the constants that build it: a session gets the broker tools only.

    No shell, Git or other built-in tool, no settings source and no MCP server other than the broker,
    so Git runs only through the host (ReferenceHost.run_vcs). `--mcp-config` names the planned
    `mcp.json` in the state folder, and the broker server is this Python with the planned broker
    script and `broker.json`, nothing else. Native enforcement stays unverified (e5).
    """
    errors, argv, seen = [], plan["argv"][1:], []
    state_dir = Path(plan.get("state_dir") or ".")
    if not plan.get("state_dir") or state_dir.resolve().is_relative_to(Path(plan["cwd"]).resolve()):
        errors.append("the plan needs a launch state folder outside the project")
    i = 0
    while i < len(argv):
        flag = argv[i]
        if flag not in LAUNCH_FLAGS or flag in seen:
            errors.append("flag not allowed or repeated: " + flag)
            i += 1
            continue
        seen.append(flag)
        expected = LAUNCH_FLAGS[flag]
        if expected is not None:
            value = argv[i + 1] if i + 1 < len(argv) else None
            if expected is ANY and (value is None or value.startswith("-")):
                errors.append(flag + " needs a value")
            elif expected is not ANY and value != expected:
                errors.append(f"{flag} must be {expected!r}")
            elif flag == "--allowedTools" and not set(value.split(",")) <= set(BROKER_TOOLS):
                errors.append("only the broker tools may be allowed: " + value)
            elif flag == "--mcp-config" and value != str(state_dir / "mcp.json"):
                errors.append("--mcp-config must name the planned mcp.json: " + value)
            i += 1
        i += 1
    missing = sorted(set(LAUNCH_FLAGS) - set(seen))
    if missing:
        errors.append("missing flags: " + ", ".join(missing))
    servers = json.loads(plan["files"].get("mcp.json", "{}")).get("mcpServers", {})
    if set(servers) != {"broker"}:
        errors.append("the only MCP server is the broker")
    elif servers["broker"] != {"command": sys.executable,
                               "args": [str(plan.get("broker_script")), str(state_dir / "broker.json")]}:
        errors.append("the broker server must be this Python with the planned broker script and broker.json")
    if set(plan["files"]) != {"broker.json", "mcp.json"}:
        errors.append("a launch writes only broker.json and mcp.json")
    errors += broker_config_errors(plan)
    if plan.get("bypass_flags") != [] or plan.get("vcs") != "host-only":
        errors.append("a session has no bypass flag and no Git path")
    return errors


def broker_config_errors(plan):
    """Check `broker.json`: the planned project and state folder, a role, a revision and a file scope.

    Each scope entry is a relative path inside the project. A path with `..`, an absolute path,
    a drive, a backslash or a `.git` part is refused: through `.git` a session could change hooks
    or configuration and get a Git path.
    """
    try:
        broker = json.loads(plan["files"].get("broker.json", ""))
    except ValueError:
        return ["broker.json is not JSON"]
    if not isinstance(broker, dict) or set(broker) != {"project", "state", "revision", "role", "scope"}:
        return ["broker.json has exactly project, state, revision, role and scope"]
    errors = []
    if broker["project"] != plan.get("cwd") or broker["state"] != plan.get("state_dir"):
        errors.append("broker.json names the planned project and state folder")
    if not all(isinstance(broker[k], str) and broker[k] for k in ("revision", "role")):
        errors.append("broker.json needs a role and a revision")
    scope = broker["scope"]
    if not isinstance(scope, list) or not scope or not all(isinstance(p, str) and p for p in scope):
        return errors + ["broker.json needs a non-empty list of file paths as scope"]
    for path in scope:
        parts = path.split("/")
        if (path.startswith("/") or "\\" in path or ":" in path
                or any(part in {"", ".", ".."} or part.lower() == ".git" for part in parts)):
            errors.append("a scope entry is a relative path inside the project: " + path)
    return errors
