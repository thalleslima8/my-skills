"""Project configuration and lockfile: build, validate and read commands."""
from __future__ import annotations

import json
from pathlib import Path
import re

try:
    from runtime import validate
except ImportError:  # installed package
    from ai_dev_runtime.runtime import validate

COMMANDS = ("build", "test", "lint", "start")
SHELLS = {"sh", "bash", "zsh", "dash", "fish", "csh", "tcsh", "ksh", "cmd", "powershell", "pwsh", "command"}


def default_config(source, version, adapters):
    """New projects start with every command undefined (null) and the strict floor."""
    return {
        "format": 1,
        "framework": {"source": source, "version": version},
        "adapters": sorted(set(adapters)),
        "stack": {"languages": [], "frameworks": []},
        "commands": dict.fromkeys(COMMANDS),
        "workflow": {"default": "delivery", "autonomy": "supervised"},
        "quality": {"full_review": True, "delta_review": True, "max_fix_rounds": 2},
        "approvals": {"require_human": ["merge"], "extra_deny": []},
        "extensions": [],
    }


def _schema(core, name):
    return json.loads((Path(core) / "schemas" / (name + ".json")).read_text(encoding="utf-8"))


def validate_config(doc, core):
    """Validate against the schema of the pinned framework, then the rules a schema cannot state."""
    validate(doc, _schema(core, "project-config"))
    for name in doc["extensions"]:
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or not (Path(core) / "extensions" / name / "SKILL.md").is_file():
            raise ValueError("unknown extension: " + name)
    for name, command in doc["commands"].items():
        if command is None:
            continue
        executable = re.split(r"[\\/]", command["argv"][0])[-1].lower()
        if executable.removesuffix(".exe") in SHELLS:
            raise ValueError(f"command {name} must not start a shell; use a structured argv")
        if any(part in {".", ".."} for part in command.get("cwd", "").split("/")):
            raise ValueError(f"command {name} has an unsafe working directory")
    return doc


def validate_lock(doc, core):
    validate(doc, _schema(core, "project-lock"))
    paths = [row["path"] for row in doc["files"]]
    if paths != sorted(paths):
        raise ValueError("lock files must be sorted by path")
    return doc


def command_argv(config, name):
    """Return the argv of a project command or fail with an actionable message."""
    if name not in COMMANDS:
        raise ValueError("unknown command: " + name)
    command = config["commands"].get(name)
    if command is None:
        raise ValueError(f"command '{name}' is not defined: set commands.{name} to an object with "
                         "an argv list in .ai-dev/config.json")
    return {"argv": list(command["argv"]), "cwd": command.get("cwd", "."),
            "timeout_seconds": command.get("timeout_seconds", 600)}
