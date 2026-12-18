"""Deterministic workflow controls. Call only from a trusted host process."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import hashlib
import hmac
import json
import os
import re
import stat
import tempfile
import time
import threading

CORE = Path(__file__).resolve().parents[1]
MAX_STATE_BYTES = 1_000_000


def validate(value, schema, location="$", definitions=None):
    """Validate the restricted JSON Schema vocabulary used by the core."""
    if definitions is None:
        definitions = schema.get("$defs", {})
    if "$ref" in schema:
        ref = schema["$ref"]
        if set(schema) != {"$ref"} or not ref.startswith("#/$defs/") or ref[8:] not in definitions:
            raise ValueError(f"{location}: unsupported schema reference")
        return validate(value, definitions[ref[8:]], location, definitions)
    known = {
        "$schema", "$id", "title", "type", "const", "enum", "pattern", "minimum",
        "minLength", "minItems", "maximum", "uniqueItems", "properties", "required",
        "additionalProperties", "items", "$defs",
    }
    if set(schema) - known:
        raise ValueError(f"{location}: unknown schema keyword")
    types = schema.get("type", [])
    types = types if isinstance(types, list) else [types]
    mapping = {"object": dict, "array": list, "string": str, "integer": int,
               "boolean": bool, "null": type(None)}
    if types and not any(type(value) is mapping[t] for t in types):
        raise ValueError(f"{location}: invalid type")
    if "const" in schema and value != schema["const"]:
        raise ValueError(f"{location}: invalid constant")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{location}: unknown value")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        if set(schema.get("required", ())) - value.keys():
            raise ValueError(f"{location}: required field missing")
        if schema.get("additionalProperties") is False and value.keys() - properties.keys():
            raise ValueError(f"{location}: unexpected field")
        for key in value.keys() & properties.keys():
            validate(value[key], properties[key], f"{location}.{key}", definitions)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise ValueError(f"{location}: missing items")
        if schema.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            raise ValueError(f"{location}: duplicate item")
        for index, item in enumerate(value):
            if "items" in schema:
                validate(item, schema["items"], f"{location}[{index}]", definitions)
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            raise ValueError(f"{location}: empty value")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise ValueError(f"{location}: invalid format")
    if type(value) is int and "minimum" in schema and value < schema["minimum"]:
        raise ValueError(f"{location}: below minimum")
    if type(value) is int and "maximum" in schema and value > schema["maximum"]:
        raise ValueError(f"{location}: above maximum")


def schema_check(name, value):
    validate(value, json.loads((CORE / "schemas" / (name + ".json")).read_text()))


def ready_stages(workflow, completed):
    stages = workflow["stages"]
    seen = set()
    for row in stages:
        if row["id"] in seen or not set(row["after"]) <= seen:
            raise ValueError("invalid workflow ordering")
        seen.add(row["id"])
    if not set(completed) <= seen:
        raise ValueError("unknown completed stage")
    for row in stages:
        if row["id"] in completed and not set(row["after"]) <= set(completed):
            raise ValueError("completed stage is missing prerequisites")
    return [row for row in stages if row["id"] not in completed and set(row["after"]) <= set(completed)]


def is_link(path):
    """True for symlinks and, on Windows, junctions and other name surrogates.

    Cloud-storage placeholders are reparse points too, but they do not redirect
    the path, so only tags with the name-surrogate bit count.
    """
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_reparse_tag", 0) & 0x20000000)


def migration_safe_path(root, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("invalid relative path")
    pieces = relative.split("/")
    if any(x in {"", ".", ".."} for x in pieces) or ":" in relative:
        raise ValueError("unsafe relative path")
    root = Path(root)
    if not root.is_dir() or is_link(root):
        raise ValueError("root must be a trusted directory")
    cursor = root
    for part in pieces:
        cursor = cursor / part
        if is_link(cursor):
            raise ValueError("symbolic links and junctions not allowed")
    return cursor


def atomic_write(path, data, mode=0o600):
    fd, name = tempfile.mkstemp(prefix=".ai-dev-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), mode) if hasattr(os, 'fchmod') else os.chmod(name, mode)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _replace(source, target):
    # Windows refuses to replace a file that a reader holds open. Readers close quickly.
    for attempt in range(50):
        try:
            return os.replace(source, target)
        except PermissionError:
            if os.name != "nt" or attempt == 49:
                raise
            time.sleep(0.02)


def _read_bytes(path):
    # A reader without the lock can meet a replace in progress on Windows.
    for attempt in range(50):
        try:
            return path.read_bytes()
        except PermissionError:
            if os.name != "nt" or attempt == 49:
                raise
            time.sleep(0.02)


LOCK_SECONDS = 30  # below the hook timeout of the harness
_HELD = {}


@contextmanager
def locked(root):
    """Hold the state of one project for a whole read, change and write.

    The operating system releases the lock when the holder ends, so no stale lock stays.
    Reentrant inside one thread.
    """
    path = migration_safe_path(root, ".ai-dev-state/session.flock")
    key = (str(path), threading.get_ident())
    if key in _HELD:
        yield
        return
    path.parent.mkdir(exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        deadline = time.monotonic() + LOCK_SECONDS
        while not _try_lock(fd):
            if time.monotonic() > deadline:
                raise ValueError("the run state is busy; the change was not recorded")
            time.sleep(0.02)
        _HELD[key] = True
        try:
            # Every framework writer holds this lock, so an older write lock is a leftover.
            migration_safe_path(root, ".ai-dev-state/session.lock").unlink(missing_ok=True)
            yield
        finally:
            del _HELD[key]
    finally:
        os.close(fd)  # closing releases the lock


def _try_lock(fd):
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def handle_relative_write_supported():
    return (os.name != "nt" and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW")
            and os.open in os.supports_dir_fd and os.unlink in os.supports_dir_fd)


def replace_file_below(root, relative, data, mode=0o600):
    """Write one file under root without trusting a path that may change while we work.

    On POSIX every directory is opened with O_NOFOLLOW relative to its parent
    handle, so a directory swapped for a link after the path check is refused.
    Windows has no equivalent here: it keeps the check-then-write window (T5).
    """
    if not handle_relative_write_supported():
        target = migration_safe_path(root, relative)
        return atomic_write(target, data, mode=mode)
    parts = relative.split("/")
    if any(p in {"", ".", ".."} for p in parts):
        raise ValueError("unsafe relative path")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root, flags)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        name = ".ai-dev-" + os.urandom(8).hex()
        out = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=fd)
        try:
            with os.fdopen(out, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(name, parts[-1], src_dir_fd=fd, dst_dir_fd=fd)
        except BaseException:
            try:
                os.unlink(name, dir_fd=fd)
            except OSError:
                pass
            raise
    finally:
        os.close(fd)


STATE_TYPES = {"checkpoint", "run", "session"}


def _state_paths(root, name):
    if name not in STATE_TYPES:
        raise ValueError("unknown state type")
    return (migration_safe_path(root, f".ai-dev-state/{name}.json"),
            migration_safe_path(root, f".ai-dev-state/{name}.lock"))


def state_read(root, name="checkpoint"):
    path, _ = _state_paths(root, name)
    if not path.exists():
        return None, None
    if not path.is_file() or path.stat().st_size > MAX_STATE_BYTES:
        raise ValueError("invalid checkpoint file")
    data = _read_bytes(path)
    value = json.loads(data)
    schema_check(name, value)
    return value, hashlib.sha256(data).hexdigest()


def state_write(root, value, expected_digest, name="checkpoint"):
    schema_check(name, value)
    payload = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    if len(payload) > MAX_STATE_BYTES:
        raise ValueError("checkpoint too large")
    path, lock = _state_paths(root, name)
    path.parent.mkdir(exist_ok=True)
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        if state_read(root, name)[1] != expected_digest:
            raise ValueError("checkpoint changed; reload before retry")
        atomic_write(path, payload)
    finally:
        lock.unlink()
    return hashlib.sha256(payload).hexdigest()


def resume(root, current_branch, current_head):
    state, digest = state_read(root)
    if not state or (state["branch"], state["revision"]) != (current_branch, current_head):
        raise ValueError("checkpoint does not match the current branch and revision")
    return state, digest


@dataclass(frozen=True)
class TrustedContext:
    """Provisioned by the host, never populated from a model request."""
    role: str
    scope: tuple[str, ...] = ()
    isolation_verified: bool = False
    synthetic_data_verified: bool = False
    mode: str = "work"              # "investigate" reports findings and changes nothing
    fix_confirmed: bool = False     # the user answered "yes" to "May I apply this fix?"
    approvals: tuple[str, ...] = ()  # operations a verified approval covers


def authorize(context, operation, relative_path=None):
    policy = json.loads((CORE / "policies" / "roles.json").read_text())
    if operation in policy["deny"] or operation not in policy["roles"].get(context.role, ()):
        raise PermissionError(f"operation denied: {operation}")
    if context.mode == "investigate" and operation in policy.get("investigation_denies", ()):
        raise PermissionError("investigation mode reports and waits; it changes nothing")
    if operation in policy.get("needs_confirmation", ()) and not context.fix_confirmed:
        raise PermissionError("ask the user before applying the fix")
    if operation in policy.get("needs_approval", ()) and operation not in context.approvals:
        raise PermissionError("this operation needs a verified approval")
    if (operation == "read-context" and context.role in policy.get("domain_only_roles", ())
            and relative_path and Path(relative_path).suffix.lower() in policy.get("source_suffixes", ())):
        raise PermissionError("this role judges the domain and does not read source code")
    if operation in {"run-isolated-test", "provision-isolated-fixture"} and not (
        context.isolation_verified and context.synthetic_data_verified
    ):
        raise PermissionError("verified isolation and synthetic data required")
    if operation in {"write-product-scope", "write-infra-scope"} and not (
        relative_path and relative_path in context.scope
    ):
        raise PermissionError("write is not in approved scope")


class Broker:
    """A host-owned allowlist of narrow callbacks; no shell fallback."""
    def __init__(self, root, context, handlers):
        self.root = Path(root)
        self.context = context
        self.handlers = dict(handlers)

    def invoke(self, operation, *, relative_path=None):
        authorize(self.context, operation, relative_path)
        path = migration_safe_path(self.root, relative_path) if relative_path is not None else None
        if operation not in self.handlers:
            raise PermissionError("operation is not installed")
        return self.handlers[operation](path)


def approval_payload(value):
    return json.dumps({k: v for k, v in value.items() if k != "signature"},
                      sort_keys=True, separators=(",", ":")).encode()


def valid_approval(value, key, maintainers, repository, revision):
    schema_check("approval", value)
    # A key from JSON is text, not bytes: refuse it instead of failing inside hmac.
    if not isinstance(key, (bytes, bytearray)) or len(key) < 32:
        return False
    if not isinstance(maintainers, (list, tuple, set, frozenset)) or value["maintainer"] not in maintainers:
        return False
    if value["repository"] != repository or value["revision"] != revision:
        return False
    signature = hmac.new(key, approval_payload(value), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, value["signature"])


def delivery_errors(requirements, evidence, *, trusted_revision, repository,
                    approval_key=None, maintainers=(), approval_checker=None):
    """Interpret trusted host evidence against separately supplied requirements."""
    schema_check("requirements", requirements)
    schema_check("evidence", evidence)
    errors = []
    if evidence["revision"] != trusted_revision:
        errors.append("evidence does not describe the current revision")
    by_id = {}
    for result in evidence["criteria"]:
        if result["id"] in by_id:
            errors.append("duplicate criterion: " + result["id"])
        by_id[result["id"]] = result
    for criterion in requirements["mandatory"]:
        result = by_id.get(criterion)
        if not result or result["status"] != "pass" or not result["references"]:
            errors.append("mandatory criterion lacks passing evidence: " + criterion)
    for finding in evidence["findings"]:
        if finding["status"] != "open":
            continue
        # A finding without a level is treated as SHOULD, so omission cannot pass.
        level = finding.get("level", "should")
        if finding["severity"] == "critical":
            errors.append("open critical finding: " + finding["id"])
        elif level == "must":
            # Late or not, only an authenticated exception releases a MUST rule.
            if finding.get("rule") not in evidence["must_exceptions"]:
                errors.append("open MUST finding: " + finding["id"])
        elif level == "should" and not finding["late"] and "deviation" not in finding:
            errors.append("open SHOULD finding: " + finding["id"])
    for failure in evidence.get("test_failures", ()):
        if failure["classification"] == "B" and "decision" not in failure:
            errors.append("rule change lacks a decision: " + failure["test"])
        if not failure.get("resolved"):
            errors.append("test failure is not resolved: " + failure["test"])
    if not evidence["isolated_tests_verified"]:
        errors.append("test isolation has not been verified by the host")
    if not evidence["full_review_verified"]:
        errors.append("full review is missing")
    if evidence["open_critical_decisions"]:
        errors.append("critical decision pending")
    for violation in evidence["must_exceptions"]:
        def authentic(a):
            schema_check("approval", a)
            if approval_checker is not None:  # signature service with one-use receipts
                return (a["repository"], a["revision"]) == (repository, trusted_revision) and bool(
                    approval_checker(a))
            return valid_approval(a, approval_key, maintainers, repository, trusted_revision)
        if not any(a["rule"] == violation and authentic(a) for a in evidence["approvals"]):
            errors.append("MUST exception lacks authenticated human approval: " + violation)
    return errors
