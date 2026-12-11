"""Reference implementation for host-owned scoped edits and run persistence.

Do not import this module into a model-controlled process. It is a local
integration library, not a network listener or an OS security boundary.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import re
import stat

import flowpolicy
from engine import (advance, get_requests, next_fix_round, record_ci, reopen, resume_session, start_composition,
                    submit)
from runtime import (Broker, TrustedContext, atomic_write, migration_safe_path, replace_file_below,
                     schema_check, state_read, state_write)

PROTECTED = frozenset({
    ".git", ".ai-dev", ".ai-dev-state", ".claude", ".agents", ".codex",
    ".ssh", ".aws", ".azure", ".github",
})
MAX_EDIT_BYTES = 512_000
OUTPUT_LOGS = 50  # saved output logs kept below state_root/output; older ones are deleted at each save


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

    def record_ci(self, actor, workflows, *, default_branch):
        """Store the CI mode of the stored run from the workflow texts this host read now."""
        state, digest = state_read(self.state_root, "run")
        self._current(state)
        new = record_ci(state, workflows, default_branch=default_branch, role=actor.role)
        return digest if new == state else state_write(self.state_root, new, digest, "run")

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

    def run_vcs(self, actor, argv, execute, *, default_branch, run_branch=None, whole=False):
        """Run a Git or GitHub command for the orchestrator after the delivery rules pass.

        `execute` is a host callable. A command that the rules refuse never reaches it. Native
        sessions have no Git tool (cli/launcher.py), so this is the only Git path of a run.
        The rules are an allowlist (`flowpolicy.git_errors`): an unknown command, option or form
        is refused. `default_branch` is the branch that the host found for the clone, or None when
        it found none. There is no default value. `run_branch` is the branch of the run when the
        host knows it; a push and a switch then name only that branch, otherwise a flow/<date> one.
        Long output is cut for a session (`bounded_output`). A host parser that needs every
        line, such as SHAs or a file list, passes `whole=True`; never give that result to a session.
        """
        if actor.role != "orchestrator":
            raise PermissionError("only the orchestrator runs Git or GitHub commands")
        if not callable(execute):
            raise ValueError("a host executor is required")
        if default_branch is not None and (not isinstance(default_branch, str) or not default_branch):
            raise ValueError("the default branch is a branch name, or None when the host found none")
        command = tuple(argv)  # read once: the executor gets the argv that was checked
        errors = flowpolicy.git_errors(list(command), default_branch=default_branch, run_branch=run_branch)
        if errors:
            raise PermissionError("command refused: " + "; ".join(errors))
        result = execute(list(command))
        return result if whole else self.bounded_output(result)

    def bounded_output(self, result):
        """Return what a session may read of a command result.

        `result` is text, bytes or a dict. Every text or bytes value of a dict (`output`, `stdout`,
        `stderr` and any other) is bounded; another value passes only when its JSON form is within
        the byte limit, and any other result type is refused. Known secret shapes are redacted
        before a text is shown or saved (`flowpolicy.redact_secrets`, best effort). A long text
        keeps its end (100 lines, about 16 kB) after a marker line, and the redacted text goes to
        `output/` below the state root, outside the project, with mode 0600 where the file system
        supports it. The host keeps the `OUTPUT_LOGS` newest logs and deletes older ones when it
        saves a log. A runner cut (`truncated`, `omitted_bytes`) stays visible in the marker and in
        the counts. Text without a secret shape and within the limit is returned unchanged.
        """
        if isinstance(result, (bytes, bytearray)):
            result = bytes(result).decode("utf-8", "replace")
        if isinstance(result, str):
            return self._bounded_text(result, 0)[0]
        if not isinstance(result, dict):
            raise ValueError("a host command returns text, bytes or a dict")
        dropped = result.get("omitted_bytes", 0) if result.get("truncated") is True else 0
        shown, cuts = {}, {}
        for key, value in result.items():
            if isinstance(value, (bytes, bytearray)):
                value = bytes(value).decode("utf-8", "replace")
            if isinstance(value, str):
                shown[key], cut = self._bounded_text(value, dropped if key == "output" else 0)
                if cut:
                    cuts[key] = cut
            elif value is None or isinstance(value, (bool, int, float)) or len(
                    json.dumps(value, default=str).encode("utf-8")) <= flowpolicy.MAX_SHOWN_BYTES:
                shown[key] = value
            else:
                raise ValueError(f"result field {key} is over the output limit and is not text")
        if not cuts and shown == result:
            return result
        if cuts:
            shown.update(truncated=True, cuts=cuts)
        return shown

    def _bounded_text(self, text, dropped):
        """Return (shown text, cut facts or None). `dropped`: bytes that the runner already cut."""
        clean, redacted = flowpolicy.redact_secrets(text)
        view = flowpolicy.tail_for_context(clean, None)
        if not view["truncated"] and not dropped:
            return clean, None
        data = clean.encode("utf-8", "replace")
        path = migration_safe_path(self.state_root, "output/" + hashlib.sha256(data).hexdigest()[:32] + ".log")
        path.parent.mkdir(mode=0o700, exist_ok=True)
        atomic_write(path, data)
        logs = sorted(path.parent.glob("*.log"), key=lambda p: p.stat().st_mtime_ns, reverse=True)
        for old in logs[OUTPUT_LOGS:]:
            if old != path:
                old.unlink(missing_ok=True)
        source = f"the runner dropped the first {dropped} bytes; of the rest, " if dropped else ""
        saved = "the output it received" if dropped else "the output"
        marker = (f"[output cut: {source}{view['omitted']} lines and {view['omitted_bytes']} bytes not shown;"
                  f" the host saved {saved} to {path}; {redacted} secret shapes redacted, best effort]")
        cut = {"saved_to": str(path), "omitted_lines": view["omitted"],
               "omitted_bytes": view["omitted_bytes"] + dropped, "runner_dropped_bytes": dropped,
               "redacted": redacted}
        return marker + "\n" + view["show"], cut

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
        return self.bounded_output(Broker(self.project_root, actor, {
            "run-isolated-test": lambda _: trusted_runner()
        }).invoke("run-isolated-test"))
