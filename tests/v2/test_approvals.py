from pathlib import Path
from unittest import mock
import hashlib
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import approvals
import runtime as rt

REV = "a" * 40
NOW = 1_000_000
D = hashlib.sha256(b"content").hexdigest()


class FakeVerifier:
    """A test double: a signature is valid when it equals the SHA-256 of the payload."""
    def __init__(self):
        self.calls = []

    def verify(self, payload, signature, identity):
        self.calls.append(identity)
        return signature == hashlib.sha256(payload).hexdigest().encode()


class ApprovalServiceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.verifier = FakeVerifier()
        self.service = self.make()

    def make(self):
        return approvals.ApprovalService(self.root, self.verifier, {"alice@example.invalid": "alice"})

    def challenge(self, **changes):
        arguments = dict(operation="approve-must-exception", rule="API-1", decision="DA-001",
                         scope=["a.py"], content_digest=D, policy_digest=D,
                         repository="owner/project", revision=REV, now=NOW)
        return self.service.issue(**{**arguments, **changes})

    def sign(self, nonce):
        return hashlib.sha256(self.service.payload(nonce)).hexdigest().encode()

    def accept(self, challenge, **changes):
        arguments = dict(identity="alice@example.invalid", signature=self.sign(challenge["nonce"]),
                         now=NOW + 10, reason="fixture")
        return self.service.accept(challenge["nonce"], **{**arguments, **changes})

    def gate(self, record, checker, revision=REV):
        evidence = dict(version=1, revision=REV, criteria=[dict(id="AC-1", status="pass", references=["x"])],
                        findings=[dict(id="F1", severity="medium", status="open", late=False,
                                       level="must", rule="API-1")],
                        isolated_tests_verified=True, full_review_verified=True,
                        open_critical_decisions=[], must_exceptions=["API-1"], approvals=[record])
        return rt.delivery_errors({"version": 1, "mandatory": ["AC-1"]}, evidence,
                                  trusted_revision=revision, repository="owner/project",
                                  approval_checker=checker)

    def test_signed_challenge_releases_exactly_one_must_exception(self):
        record = self.accept(self.challenge())
        self.assertEqual(self.gate(record, self.service.checker()), [])
        self.assertEqual(self.verifier.calls, ["alice@example.invalid"])

    def test_receipt_survives_a_restart_and_the_challenge_cannot_be_replayed(self):
        challenge = self.challenge()
        record = self.accept(challenge)
        again = self.make()
        self.assertEqual(self.gate(record, again.checker()), [])
        with self.assertRaisesRegex(PermissionError, "unknown or already used"):
            again.accept(challenge["nonce"], "alice@example.invalid", b"x",
                         now=NOW + 11, reason="replay")

    def test_expired_untrusted_and_forged_signatures_are_refused_and_not_consumed(self):
        challenge = self.challenge(ttl=60)
        for changes, message in (({"now": NOW + 61}, "expired"),
                                 ({"identity": "mallory@example.invalid"}, "not trusted"),
                                 ({"signature": b"forged"}, "not valid")):
            with self.subTest(changes=changes), self.assertRaisesRegex(PermissionError, message):
                self.accept(challenge, **changes)
        self.assertEqual(self.gate(self.accept(challenge), self.service.checker()), [])

    def test_record_is_bound_to_rule_revision_repository_and_receipt(self):
        record = self.accept(self.challenge())
        checker = self.service.checker()
        for field, value in (("rule", "OTHER-1"), ("revision", "b" * 40), ("repository", "x/y"),
                             ("maintainer", "bob"), ("reason", "changed"), ("signature", "0" * 64)):
            forged = {**record, field: value}
            with self.subTest(field=field):
                self.assertTrue(self.gate(forged, checker))
        self.assertTrue(self.gate(record, checker, revision="b" * 40))
        self.assertTrue(self.gate(record, lambda a: False))

    def test_issue_validates_lifetime_and_digests_and_identifiers_are_safe(self):
        for changes in ({"ttl": 0}, {"ttl": 7200}, {"content_digest": "short"}, {"policy_digest": "x"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.challenge(**changes)
        with self.assertRaises(ValueError):
            self.service.payload("../../etc/passwd")

    def test_ssh_verifier_builds_one_fixed_command_and_rejects_odd_identities(self):
        verifier = approvals.SshKeygenVerifier("allowed_signers")
        with mock.patch.object(approvals.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertTrue(verifier.verify(b"payload", b"sig", "alice@example.invalid"))
            argv = run.call_args.args[0]
            self.assertEqual(argv[:8], ["ssh-keygen", "-Y", "verify", "-f", "allowed_signers", "-I",
                                        "alice@example.invalid", "-n"])
            self.assertEqual(run.call_args.kwargs["input"], b"payload")
            run.return_value.returncode = 255
            self.assertFalse(verifier.verify(b"payload", b"sig", "alice@example.invalid"))
            run.reset_mock()
            self.assertFalse(verifier.verify(b"payload", b"sig", "-oProxyCommand=x"))
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
