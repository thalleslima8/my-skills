"""Isolated test runner interface. Execution fails closed when isolation is missing.

A runner builds its own command from a fixed policy. The caller passes only an
argv list, an image pinned by digest and a copy of the scope. It cannot add a
mount, a network, a privilege or an environment variable.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import subprocess

IMAGE = re.compile(r"[a-z0-9][a-z0-9._/-]{0,127}@sha256:[0-9a-f]{64}")
MAX_OUTPUT = 200_000


@dataclass(frozen=True)
class RunSpec:
    argv: tuple
    image: str
    workdir: Path          # a scoped copy that the caller owns; never the project itself
    timeout: int = 600
    memory_mb: int = 512
    cpus: float = 1.0


def captured(exit_code, data):
    """Keep the end of the output, where failures are reported, and mark a cut with its size."""
    result = {"exit_code": exit_code, "output": data[-MAX_OUTPUT:].decode("utf-8", "replace")}
    if len(data) > MAX_OUTPUT:
        result.update(truncated=True, omitted_bytes=len(data) - MAX_OUTPUT)
    return result


class RunnerUnavailable(RuntimeError):
    """The capability is missing; the operation must not run elsewhere."""


class Runner(ABC):
    name = "abstract"

    @abstractmethod
    def available(self):
        """Return (ok, explanation). Must not start untrusted code."""

    @abstractmethod
    def run(self, spec):
        """Return a dict with exit_code, output and the isolation facts the runner enforced."""


def check_spec(spec):
    if not isinstance(spec, RunSpec) or not isinstance(spec.argv, (tuple, list)) or not spec.argv or not all(isinstance(a, str) and a for a in spec.argv):
        raise ValueError("argv must be a non-empty list of strings")
    if not IMAGE.fullmatch(spec.image):
        raise ValueError("image must be pinned by sha256 digest")
    if not 1 <= spec.timeout <= 3600 or not 64 <= spec.memory_mb <= 4096 or not 0 < spec.cpus <= 4:
        raise ValueError("resource limits are outside the allowed range")
    if not Path(spec.workdir).is_dir():
        raise ValueError("workdir must be an existing directory")


class DockerRunner(Runner):
    name = "docker"

    def __init__(self, executable="docker", execute=None):
        self.executable = executable
        self._execute = execute or self._subprocess

    def available(self):
        path = shutil.which(self.executable)
        if not path:
            return False, "Docker is not on PATH. Install it to enable isolated test runs."
        try:
            info = self._execute([path, "info", "--format", "{{.ServerVersion}}"], 20, None)
        except (OSError, subprocess.TimeoutExpired) as error:
            return False, f"Docker did not answer: {error}"
        if info["exit_code"]:
            return False, "The Docker daemon is not reachable."
        return True, "Docker " + info["output"].strip()

    @staticmethod
    def _subprocess(argv, timeout, _spec):
        run = subprocess.run(argv, capture_output=True, timeout=timeout)
        return captured(run.returncode, run.stdout + run.stderr)

    def command(self, spec):
        """The only command this runner starts. No input can change a flag."""
        check_spec(spec)
        return [self.executable, "run", "--rm", "--pull", "never", "--network", "none",
                "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--pids-limit", "256", "--memory", f"{spec.memory_mb}m", "--cpus", str(spec.cpus),
                "--user", "65534:65534", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                "--mount", f"type=bind,source={Path(spec.workdir).resolve()},target=/work",
                "--workdir", "/work", "--env", "HOME=/tmp", spec.image, *spec.argv]

    def run(self, spec):
        command = self.command(spec)
        ok, why = self.available()
        if not ok:
            raise RunnerUnavailable(why)
        result = self._execute(command, spec.timeout, spec)
        return {**result, "runner": self.name, "network": "none", "privileged": False,
                "docker_socket": False, "root_filesystem": "read-only"}
