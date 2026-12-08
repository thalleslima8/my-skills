"""Reference implementation for host-owned scoped edits and run persistence.

Do not import this module into a model-controlled process. It is a local
integration library, not a network listener or an OS security boundary.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import re
import stat

import flowpolicy
from engine import advance, get_requests, next_fix_round, reopen, resume_session, start_composition, submit
from runtime import Broker, TrustedContext, replace_file_below, schema_check, state_read, state_write

PROTECTED = frozenset({
    ".git", ".ai-dev", ".ai-dev-state", ".claude", ".agents", ".codex",
    ".ssh", ".aws", ".azure", ".github",
})
MAX_EDIT_BYTES = 512_000


class ReferenceHost:
    """Bind the project and authenticate callers outside this class."""
    def __init__(self, state_root, project_root, revision):
        self.state_root = Path(state_root)
        self.project_root = Path(project_root)
        self.revision = revision
        if self.state_root.resolve().is_relative_to(self.project_root.resolve()):
            raise ValueError("store trusted state outside the project")

    def begin(self, state):
        self._current(state)
        return state_write(self.state_root, state, None, "run")

    def _current(self, state):
        if not state or state["revision"] != self.revision:
            raise ValueError("run does not match the trusted revision")

    def requests(self, context, scopes):
        state, _ = state_read(self.state_root, "run")
        self._current(state)
        return get_requests(state, context, scopes)

    def complete(self, stage, actor, report, **facts):
        state, digest = state_read(self.state_root, "run")
        self._current(state)
        new = submit(state, stage, actor.role, report, **facts)
        return state_write(self.state_root, new, digest, "run")

    def resume_stage(self, stage, actor):
        state, digest = state_read(self.state_root, "run")
        self._current(state)
        return state_write(self.state_root, reopen(state, stage, actor.role), digest, "run")

    def begin_composition(self, run_id, branch, name, *, task=None):
        return self.begin(start_composition(run_id, branch, self.revision, name, task=task))

    def advance_workflow(self, actor):
        state, digest = state_read(self.state_root, "run")
        self._current(state)
        return state_write(self.state_root, advance(state, actor.role), digest, "run")

    def resume_session(self, actor):
        """A new session continues a run that paused at a boundary."""
        state, digest = state_read(self.state_root, "run")
        self._current(state)
        return state_write(self.state_root, resume_session(state, actor.role), digest, "run")

    def run_state(self):
        state, _ = state_read(self.state_root, "run")
        return state

    def start_fix_round(self, actor, kind):
        """Move the stored run to this host's corrected revision.

        The stored counters apply after a restart. An exhausted budget is
        written to the run as a blocker before the error.
        """
        state, digest = state_read(self.state_root, "run")
        if not state:
            raise ValueError("no run to correct")
        new = next_fix_round(state, kind, actor.role, self.revision)
        digest = state_write(self.state_root, new, digest, "run")
        if "blocker" in new:
            raise ValueError("run is blocked: " + new["blocker"])
        return digest

    def run_vcs(self, actor, argv, execute, *, default_branch="main"):
        """Run a Git or GitHub command for the orchestrator after the delivery rules pass.

        `execute` is a host callable. A command that the rules refuse never reaches it.
        """
        if actor.role != "orchestrator":
            raise PermissionError("only the orchestrator runs Git or GitHub commands")
        if not callable(execute):
            raise ValueError("a host executor is required")
        errors = flowpolicy.git_errors(list(argv), default_branch=default_branch)
        if errors:
            raise PermissionError("command refused: " + "; ".join(errors))
        return execute(list(argv))

    def apply_text_proposal(self, actor, relative_path, expected_digest, content):
        """Apply a single approved product edit; no shell or binary payload."""
        parts = relative_path.split("/")
        # Windows and default macOS volumes ignore case; Windows also drops
        # trailing dots and spaces, so compare the name the filesystem will open.
        names = [p.rstrip(". ").casefold() for p in parts]
        # A Windows 8.3 alias such as GIT~1 can name a protected directory.
        if any(p in PROTECTED or p.startswith(".env") or re.search(r"~[0-9]", p) for p in names):
            raise PermissionError("protected path")
        payload = content.encode("utf-8")
        if len(payload) > MAX_EDIT_BYTES or b"\0" in payload:
            raise ValueError("proposal is too large or not a text edit")

        def handler(path):
            if not path.parent.is_dir():
                raise ValueError("parent path is not provisioned by the host")
            if path.exists():
                if not path.is_file() or path.stat().st_size > MAX_EDIT_BYTES:
                    raise ValueError("existing path is not an eligible text file")
                mode = stat.S_IMODE(path.stat().st_mode)
                previous = path.read_bytes()
                previous.decode("utf-8")
                if b"\0" in previous:
                    raise ValueError("existing file is not plain text")
                current_digest = hashlib.sha256(previous).hexdigest()
            else:
                current_digest = None
                mode = 0o644
            if current_digest != expected_digest:
                raise ValueError("file changed since proposal was reviewed")
            replace_file_below(self.project_root, relative_path, payload, mode=mode & 0o777)
            return hashlib.sha256(payload).hexdigest()

        return Broker(self.project_root, actor, {"write-product-scope": handler}).invoke(
            "write-product-scope", relative_path=relative_path
        )

    def run_tests(self, actor, trusted_runner, *, services):
        """Run a host-selected test fixture. Never accept a model command.

        `services` lists the long-running local services the tests use, as host facts valid against
        `services.json`; an empty list declares that there are none. A stale service refuses the run
        before it reaches `trusted_runner`. The host refuses; it does not restart the service.
        """
        if not isinstance(actor, TrustedContext) or not callable(trusted_runner):
            raise ValueError("trusted actor and fixture runner are required")
        try:
            schema_check("services", services)
        except ValueError as error:
            raise ValueError("declare the long-running local services as a list, [] for none: "
                             + str(error)) from None
        stale = flowpolicy.stale_service_errors(services, revision=self.revision)
        if stale:
            raise PermissionError("tests refused: " + "; ".join(stale))
        return Broker(self.project_root, actor, {
            "run-isolated-test": lambda _: trusted_runner()
        }).invoke("run-isolated-test")
