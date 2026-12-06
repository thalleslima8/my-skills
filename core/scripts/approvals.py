"""One-use human approval challenges, checked by a signer verifier outside the model.

The service never creates or reads a private key. A verifier object answers one
question: did this identity sign these exact bytes? Enrollment of a signer and
the act of signing are human operations outside this library.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile

from runtime import atomic_write, migration_safe_path

NAMESPACE = "ai-dev-approval"
MAX_TTL = 3600


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


class SshKeygenVerifier:
    """Verify an SSH signature with `ssh-keygen -Y verify` and an allowed_signers file."""

    def __init__(self, allowed_signers, namespace=NAMESPACE, executable="ssh-keygen"):
        self.allowed_signers, self.namespace, self.executable = str(allowed_signers), namespace, executable

    def verify(self, payload, signature, identity):
        if not re.fullmatch(r"[A-Za-z0-9._@-]{1,64}", identity):
            return False
        with tempfile.TemporaryDirectory() as folder:
            sig = Path(folder) / "approval.sig"
            sig.write_bytes(signature)
            run = subprocess.run([self.executable, "-Y", "verify", "-f", self.allowed_signers,
                                  "-I", identity, "-n", self.namespace, "-s", str(sig)],
                                 input=payload, capture_output=True, timeout=30)
        return run.returncode == 0


class ApprovalService:
    """Issue challenges and turn a valid signature into a single-use receipt."""

    def __init__(self, state_root, verifier, signers):
        """`signers` maps a verifier identity to a maintainer name, from a trusted file."""
        self.root = Path(state_root)
        self.verifier = verifier
        self.signers = dict(signers)

    def _path(self, kind, name):
        if not re.fullmatch(r"[0-9a-f]{32,64}", name):
            raise ValueError("invalid approval identifier")
        return migration_safe_path(self.root, f"approvals/{kind}/{name}.json")

    def _folder(self, kind):
        folder = self.root / "approvals" / kind
        folder.mkdir(parents=True, exist_ok=True)

    def issue(self, *, operation, rule, decision, scope, content_digest, policy_digest,
              repository, revision, now, ttl=900):
        if not 0 < ttl <= MAX_TTL:
            raise ValueError("invalid lifetime")
        for name, value in (("content_digest", content_digest), ("policy_digest", policy_digest)):
            if not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError(name + " must be a SHA-256 digest")
        challenge = {"operation": operation, "rule": rule, "decision": decision,
                     "scope": sorted(scope), "content_digest": content_digest,
                     "policy_digest": policy_digest, "repository": repository,
                     "revision": revision, "nonce": secrets.token_hex(16),
                     "expires_at": int(now) + int(ttl)}
        self._folder("pending")
        self._folder("used")
        self._folder("receipts")
        with open(self._path("pending", challenge["nonce"]), "xb") as handle:
            handle.write(_canonical(challenge))
        return challenge

    def payload(self, nonce):
        """The exact bytes a person is asked to sign."""
        return self._path("pending", nonce).read_bytes()

    def accept(self, nonce, identity, signature, *, now, reason):
        """Check the signature, consume the challenge once and return an evidence record."""
        pending = self._path("pending", nonce)
        if identity not in self.signers:
            raise PermissionError("signer is not trusted")
        if not pending.exists():
            raise PermissionError("unknown or already used challenge")
        payload = pending.read_bytes()
        challenge = json.loads(payload)
        if now > challenge["expires_at"]:
            raise PermissionError("challenge expired")
        if not self.verifier.verify(payload, signature, identity):
            raise PermissionError("signature is not valid")
        try:  # exclusive creation makes a second use fail even in a race
            with open(self._path("used", nonce), "xb") as handle:
                handle.write(b"used")
        except FileExistsError:
            raise PermissionError("challenge already used") from None
        pending.unlink()
        receipt = {"challenge": challenge, "identity": identity,
                   "maintainer": self.signers[identity], "reason": reason}
        body = _canonical(receipt)
        digest = hashlib.sha256(body).hexdigest()
        atomic_write(self._path("receipts", digest), body)
        return {"rule": challenge["rule"], "decision": challenge["decision"],
                "maintainer": self.signers[identity], "repository": challenge["repository"],
                "revision": challenge["revision"], "reason": reason, "signature": digest}

    def checker(self):
        """Return a function for delivery_errors: is this record backed by a receipt?"""
        def check(approval):
            try:
                path = self._path("receipts", approval["signature"])
                body = path.read_bytes()
                if hashlib.sha256(body).hexdigest() != approval["signature"]:
                    return False
                receipt = json.loads(body)
            except (OSError, ValueError, KeyError):
                return False
            challenge = receipt["challenge"]
            return (receipt["maintainer"] == approval["maintainer"]
                    and self.signers.get(receipt["identity"]) == approval["maintainer"]
                    and all(challenge[k] == approval[k]
                            for k in ("rule", "decision", "repository", "revision"))
                    and receipt["reason"] == approval["reason"])
        return check
