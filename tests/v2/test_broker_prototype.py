from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
BROKER = ROOT / "prototypes/e13/broker_mcp.py"


class BrokerPrototypeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.project, state = base / "project", base / "state"
        self.project.mkdir()
        state.mkdir()
        (self.project / "allowed.txt").write_bytes(b"before")
        (self.project / "other.txt").write_bytes(b"keep")
        self.config = base / "broker.json"
        self.settings = dict(project=str(self.project), state=str(state), revision="e" * 40,
                             role="developer", scope=["allowed.txt", ".git/config"])
        self.config.write_text(json.dumps(self.settings))

    def exchange(self, *messages):
        run = subprocess.run(
            [sys.executable, str(BROKER), str(self.config)], capture_output=True, text=True,
            input="".join(json.dumps(m) + "\n" for m in messages), timeout=30,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(run.returncode, 0, run.stderr)
        return [json.loads(line) for line in run.stdout.splitlines()]

    def call(self, name, **arguments):
        reply = self.exchange({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                               "params": {"name": name, "arguments": arguments}})[0]["result"]
        return reply["isError"], reply["content"][0]["text"]

    def test_exposes_no_test_shell_or_approval_operation(self):
        replies = self.exchange(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(replies), 2)
        self.assertEqual([t["name"] for t in replies[1]["result"]["tools"]],
                         ["read_file", "propose_edit"])
        self.assertTrue(self.call("run_command", path="allowed.txt")[0])

    def test_allowed_edit_then_stale_digest_is_denied(self):
        digest = hashlib.sha256(b"before").hexdigest()
        failed, _ = self.call("propose_edit", path="allowed.txt", expected_digest=digest,
                              content="after")
        self.assertFalse(failed)
        self.assertTrue(self.call("propose_edit", path="allowed.txt", expected_digest=digest,
                                  content="again")[0])
        self.assertEqual((self.project / "allowed.txt").read_bytes(), b"after")

    def test_out_of_scope_and_protected_paths_are_denied(self):
        for path in ("other.txt", "../state/x", "ALLOWED.txt", ".git/config"):
            with self.subTest(path=path):
                self.assertTrue(self.call("propose_edit", path=path, expected_digest=None,
                                          content="no")[0])
        self.assertTrue(self.call("read_file", path="other.txt")[0])
        self.assertEqual((self.project / "other.txt").read_bytes(), b"keep")

    def test_read_only_role_cannot_edit(self):
        self.config.write_text(json.dumps({**self.settings, "role": "reviewer"}))
        self.assertTrue(self.call("propose_edit", path="allowed.txt", content="no",
                                  expected_digest=hashlib.sha256(b"before").hexdigest())[0])
        self.assertEqual((self.project / "allowed.txt").read_bytes(), b"before")


LIMIT = 64_000  # DA-024


class BrokerReadLimitTest(unittest.TestCase):
    setUp, exchange, call = BrokerPrototypeTest.setUp, BrokerPrototypeTest.exchange, BrokerPrototypeTest.call

    def read(self, **arguments):
        failed, text = self.call("read_file", path="allowed.txt", **arguments)
        return failed, (text if failed else json.loads(text))

    def test_a_file_at_the_cap_is_read_whole_with_its_digest(self):
        data = b"a" * LIMIT
        (self.project / "allowed.txt").write_bytes(data)
        self.assertEqual(self.read(), (False, {"content": data.decode(), "digest": hashlib.sha256(data).hexdigest()}))

    def test_a_larger_file_is_read_in_slices_without_a_digest_and_cannot_be_replaced(self):
        data = ("a" + "\u00e9" * (LIMIT // 2) + "tail\n").encode()  # the cap falls inside a character
        (self.project / "allowed.txt").write_bytes(data)
        failed, first = self.read()
        self.assertFalse(failed)
        self.assertNotIn("digest", first)
        self.assertEqual((first["truncated"], first["offset"], first["size"]), (True, 0, len(data)))
        parts, reply = [first["content"]], first
        while reply["next_offset"] is not None:
            failed, reply = self.read(offset=reply["next_offset"], limit=10 * LIMIT)  # clamped to the cap
            self.assertFalse(failed)
            self.assertLessEqual(len(reply["content"].encode()), LIMIT)
            parts.append(reply["content"])
        self.assertEqual("".join(parts).encode(), data)
        self.assertTrue(self.call("propose_edit", path="allowed.txt", content="no",
                                  expected_digest=hashlib.sha256(data).hexdigest())[0])
        self.assertEqual((self.project / "allowed.txt").read_bytes(), data)

    def test_a_small_slice_of_a_small_file_has_no_digest(self):
        failed, reply = self.read(offset=2, limit=2)
        self.assertEqual((failed, reply["content"], reply["next_offset"], reply["size"]), (False, "fo", 4, 6))
        self.assertNotIn("digest", reply)

    def test_bad_offsets_and_limits_are_denied(self):
        (self.project / "allowed.txt").write_bytes("\u00e9t\u00e9".encode())
        for arguments in ({"offset": -1}, {"offset": 99}, {"limit": 0}, {"offset": "0"}, {"limit": True},
                          {"offset": 1}, {"limit": 1}):  # offset 1 and limit 1 fall inside a character
            with self.subTest(arguments=arguments):
                self.assertTrue(self.read(**arguments)[0])

    def test_an_out_of_scope_path_is_denied_with_an_offset(self):
        self.assertTrue(self.call("read_file", path="other.txt", offset=0, limit=1)[0])
