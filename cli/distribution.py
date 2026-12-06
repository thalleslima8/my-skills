"""Acquire immutable framework versions into a per-user, verified cache.

Content is read as Git blobs: no checkout, filters, hooks or imports happen
before the digest matches a pin that a person trusted.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

try:
    from runtime import atomic_write, is_link
except ImportError:  # installed package
    from ai_dev_runtime.runtime import atomic_write, is_link

DISTRIBUTED = ("ai-dev", "adapters", "cli", "core")
SCHEMES = ("https",)
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?")
SEGMENT = re.compile(r"[A-Za-z0-9_.-]*[A-Za-z0-9_-]")
RESERVED = re.compile(r"(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?", re.I)
MAX_FILES, MAX_BYTES = 2_000, 32_000_000


def home():
    return Path(os.environ.get("AI_DEV_HOME") or Path.home() / ".ai-dev")


def _read_json(path, default):
    if is_link(path):
        raise ValueError(f"{path.name} must not be a link")
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def check_source(source):
    """Only the user's own allow list names a source; a project cannot."""
    scheme = source.partition("://")[0]
    if scheme not in SCHEMES or re.search(r"[@?#\s]", source):
        raise ValueError("source must be a plain https URL without credentials")
    allowed = _read_json(home() / "sources.json", {}).get("sources", [])
    if source not in allowed:
        raise ValueError(f"source is not in the allow list: {home() / 'sources.json'}")


def content_digest(files):
    lines = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                    for name, data in sorted(files.items()))
    return hashlib.sha256(lines.encode()).hexdigest()


def check_paths(names):
    folded = {}
    for name in names:
        parts = name.split("/")
        if parts[0] not in DISTRIBUTED or not all(
            SEGMENT.fullmatch(p) and not RESERVED.fullmatch(p) for p in parts
        ):
            raise ValueError("unsafe path in release: " + repr(name))
        # Reject names that one case-insensitive volume would merge.
        for end in range(1, len(parts) + 1):
            prefix = "/".join(parts[:end])
            if folded.setdefault(prefix.casefold(), prefix) != prefix:
                raise ValueError("colliding paths in release: " + prefix)


def _git(repo, *args):
    run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                         env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if run.returncode:
        raise ValueError("git failed: " + run.stderr.decode("utf-8", "replace").strip())
    return run.stdout


def _blobs(repo, entries):
    """Read all blobs with one git process; verify each size against the tree listing."""
    names = list(entries)
    run = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], capture_output=True,
                         input="".join(entries[n][0] + "\n" for n in names).encode(),
                         env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if run.returncode:
        raise ValueError("git failed: " + run.stderr.decode("utf-8", "replace").strip())
    out, position, files = run.stdout, 0, {}
    for name in names:
        end = out.index(b"\n", position)
        oid, kind, size = out[position:end].split()
        if kind != b"blob" or oid.decode() != entries[name][0] or int(size) != entries[name][1]:
            raise ValueError("unexpected object in release: " + name)
        files[name] = out[end + 1:end + 1 + int(size)]
        position = end + 2 + int(size)
    return files


def acquire(source, version):
    """Network step: return (commit, files) for the tag of one exact version."""
    with tempfile.TemporaryDirectory() as temp:
        _git(temp, "init", "-q", "--bare")
        protocols = [x for s in SCHEMES for x in ("-c", f"protocol.{s}.allow=always")]
        _git(temp, "-c", "protocol.allow=never", *protocols, "fetch", "-q", "--depth", "1",
             "--no-tags", source, "refs/tags/v" + version)
        commit = _git(temp, "rev-parse", "FETCH_HEAD^{commit}").decode().strip()
        entries = {}
        for row in _git(temp, "ls-tree", "-r", "-z", "-l", commit, "--",
                        *DISTRIBUTED).split(b"\0"):
            if not row:
                continue
            meta, _, name = row.partition(b"\t")
            mode, kind, blob, size = meta.split()
            if kind != b"blob" or mode not in (b"100644", b"100755"):
                raise ValueError("release contains a link or submodule")
            entries[name.decode("utf-8")] = (blob.decode(), int(size))
        check_paths(entries)
        if not entries or len(entries) > MAX_FILES or sum(
            size for _, size in entries.values()
        ) > MAX_BYTES:
            raise ValueError("release content is empty or over the limit")
        files = _blobs(temp, entries)
    manifest = json.loads(files.get("core/manifest.json", b"{}"))
    if manifest.get("version") != version:
        raise ValueError("tag and core manifest name different versions")
    return commit, files


def verify_cached(digest):
    """Offline: return the cache folder only if its content still matches."""
    root = home() / "cache" / digest
    if is_link(root) or not root.is_dir():
        raise ValueError("version is not cached")
    files = {}
    for folder, folders, names in os.walk(root):
        for name in folders + names:
            if is_link(Path(folder) / name):
                raise ValueError("cache contains a link")
        for name in names:
            path = Path(folder) / name
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    if content_digest(files) != digest:
        raise ValueError("cached content does not match its digest")
    return root


def _store(files, digest):
    cache = home() / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    if (cache / digest).exists():
        return verify_cached(digest)
    temp = Path(tempfile.mkdtemp(dir=cache, prefix=".partial-"))
    try:
        for name, data in files.items():
            path = temp / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        os.replace(temp, cache / digest)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return verify_cached(digest)


def cached_pin(source, version):
    """Offline: the trusted pin of a version whose cache still verifies, or None."""
    if not VERSION.fullmatch(version):
        raise ValueError("give an exact version")
    check_source(source)
    pin = _read_json(home() / "trust.json", {}).get(f"{source} {version}")
    if not pin or not re.fullmatch(r"[0-9a-f]{64}", pin.get("content_sha256", "")):
        return None
    if not (home() / "cache" / pin["content_sha256"]).exists():
        return None
    verify_cached(pin["content_sha256"])
    return pin


def fetch(source, version, confirm=None):
    """Return the pin of a version, from the cache when possible.

    `confirm(commit, digest)` asks a person to compare the identity with an
    independent record. Without it, a version with no pin is refused.
    """
    if not VERSION.fullmatch(version):
        raise ValueError("give an exact version")
    check_source(source)
    trust = home() / "trust.json"
    pins = _read_json(trust, {})
    key = f"{source} {version}"
    pin = pins.get(key)
    if pin:
        if not re.fullmatch(r"[0-9a-f]{64}", pin["content_sha256"]):
            raise ValueError("invalid trust record")
        if (home() / "cache" / pin["content_sha256"]).exists():
            verify_cached(pin["content_sha256"])
            return {**pin, "network": False}
    commit, files = acquire(source, version)
    found = {"commit": commit, "content_sha256": content_digest(files)}
    if pin and pin != found:
        raise ValueError("release differs from the trusted pin; the tag may have moved")
    if not pin:
        if confirm is None or not confirm(found["commit"], found["content_sha256"]):
            raise ValueError("no trusted pin; first use needs confirmation at a terminal. "
                             f"Found commit {commit}, content {found['content_sha256']}")
    _store(files, found["content_sha256"])
    if not pin:
        trust.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(trust, (json.dumps({**pins, key: found}, indent=2, sort_keys=True)
                             + "\n").encode())
    return {**found, "network": True}
