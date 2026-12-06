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
    return {"argv": argv, "cwd": str(project), "claude_found": bool(claude),
            "files": {"broker.json": json.dumps(broker, indent=2), "mcp.json": json.dumps(mcp, indent=2)},
            "one_session_per_role": True, "bypass_flags": []}
