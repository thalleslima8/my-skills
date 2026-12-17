"""Behavior of the ported local API client extension (H4, API-01 to API-13).

The ported script must stay equal to the legacy script, pass the whole legacy
suite from its new location, and enforce each obligation through its own entry
point against a throw-away loopback server. No remote host is contacted.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "core/extensions/local-api-client"
LEGACY = ROOT / "plugins/workflow/skills/api"
SCRIPT = EXT / "scripts/api.py"
KEY = "ABCD1234EFGH5678IJKL"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body, headers=()):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/redirect":
            self.reply(302, {}, [("Location", "/target")])
        elif path == "/missing":
            self.reply(404, {"error": "nope"})
        elif path == "/big":
            self.reply(200, {"text": "x" * 6000})
        elif path == "/item":
            self.reply(200, {"id": "item-7", "nested": {"list": [{"k": 1}]}})
        else:
            self.reply(200, {"ok": True, "query": self.path})

    do_POST = do_GET


class ApiExtensionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="ai-dev-api-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / ".git").mkdir()
        self.run_api("init")
        self.run_api("env", "set", "baseUrl=" + self.base)

    def run_api(self, *args, code=0):
        run = subprocess.run([sys.executable, "-B", str(SCRIPT), "--root", str(self.root), *args],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def config(self, **changes):
        path = self.root / ".claude/api/config.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc.update(changes)
        path.write_text(json.dumps(doc), encoding="utf-8")

    # --- the port itself -------------------------------------------------
    def test_script_equals_legacy_and_legacy_suite_passes_from_the_new_location(self):
        norm = lambda p: p.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(norm(SCRIPT), norm(LEGACY / "scripts/api.py"))
        temp = Path(tempfile.mkdtemp(prefix="ai-dev-api-suite-"))
        self.addCleanup(shutil.rmtree, temp, True)
        (temp / "scripts").mkdir()
        (temp / "tests").mkdir()
        shutil.copy(SCRIPT, temp / "scripts/api.py")
        shutil.copy(LEGACY / "tests/test_api.py", temp / "tests/test_api.py")
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                             cwd=temp, capture_output=True, text=True, timeout=300)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        self.assertIn("OK", run.stderr)

    def test_skill_is_short_and_points_to_references(self):
        text = (EXT / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(len(text.splitlines()), 45)
        for name in ("workflow", "config-and-seed", "guardrails", "failure-diagnosis", "commands"):
            self.assertIn(f"references/{name}.md", text)
            self.assertTrue((EXT / "references" / f"{name}.md").is_file())

    # --- obligations -----------------------------------------------------
    def test_api_01_remote_hosts_are_refused_by_default(self):
        self.run_api("env", "set", "baseUrl=http://example.invalid")
        out = self.run_api("send", "GET", "/x", code=2)
        self.assertIn("not local", out)

    def test_api_02_and_09_secrets_are_masked_everywhere(self):
        self.run_api("env", "set", "apiKey=" + KEY)
        self.run_api("send", "GET", "/item?api-key=" + KEY)
        text = self.run_api("env", "show") + self.run_api("history")
        for stored in (self.root / ".claude/api/.last").rglob("*.json*"):
            text += stored.read_text(encoding="utf-8")
        self.assertNotIn(KEY, text)

    def test_api_03_seed_merges_variables_and_12_never_targets_a_remote(self):
        seed = self.root / "seed.py"
        seed.write_text('import json;print(json.dumps({"vars":{"tenant":"t1"}}))', encoding="utf-8")
        self.config(seed={"command": [sys.executable, "seed.py"]})
        self.assertIn("seed ok", self.run_api("seed"))
        self.assertIn("tenant", self.run_api("env", "show"))
        seed.write_text('import json;print(json.dumps({"baseUrl":"http://example.invalid","vars":{}}))',
                        encoding="utf-8")
        self.assertIn("non-local", self.run_api("seed", code=2))
        self.run_api("env", "set", "baseUrl=http://example.invalid")
        self.assertIn("never runs against a remote", self.run_api("seed", code=2))

    def test_api_04_variables_defaults_generated_values_and_missing_names(self):
        out = self.run_api("send", "GET", "/item/{{itemId}}", code=2)
        self.assertIn("itemId", out)
        self.assertIn("count=20", self.run_api("send", "GET", "/q", "--query", "count={{count|20}}"))
        out = self.run_api("send", "GET", "/q", "--query", "page={{page}}", "--query", "n=1")
        self.assertNotIn("page=", out.split("query")[-1])

    def test_api_05_redirects_are_shown_not_followed_and_errors_are_responses(self):
        self.assertIn("302", self.run_api("send", "GET", "/redirect"))
        self.assertIn("404", self.run_api("send", "GET", "/missing"))

    def test_api_06_body_is_truncated_and_history_is_recorded(self):
        short = self.run_api("send", "GET", "/big")
        self.assertLess(len(short), 5500)
        self.assertGreater(len(self.run_api("send", "GET", "/big", "--full")), 6000)
        self.assertIn("/big", self.run_api("history", "-n", "5"))
        self.assertTrue((self.root / ".claude/api/.last/history.jsonl").is_file())

    def test_api_07_capture_only_from_a_successful_json_response(self):
        self.run_api("send", "GET", "/item", "--capture", "itemId=$.id", "--capture", "k=$.nested.list[0].k")
        shown = self.run_api("env", "show")
        self.assertIn("item-7", shown)
        self.run_api("send", "GET", "/missing", "--capture", "other=$.error")
        self.assertNotIn("other", self.run_api("env", "show"))

    def test_api_08_saved_requests_hold_placeholders_and_stay_in_their_folder(self):
        out = self.run_api("send", "GET", "/item", "--header", "X-Api-Key: literal-secret-value",
                           "--save", "group/item")
        self.assertIn("warn", out.lower())
        self.assertTrue((self.root / ".claude/api/requests/group/item.json").is_file())
        self.run_api("send", "GET", "/item", "--save", "../../escape", code=2)
        self.assertFalse((self.root / ".claude/escape.json").exists())
        self.assertFalse((self.root / "escape.json").exists())

    @unittest.skipUnless(os.name == "posix", "file modes are POSIX")
    def test_api_10_init_restricts_the_env_file_and_never_overwrites(self):
        self.assertEqual((self.root / ".claude/api/env.local.json").stat().st_mode & 0o777, 0o600)
        ignored = (self.root / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".claude/api/env.local.json", ignored)
        before = (self.root / ".claude/api/config.json").read_text(encoding="utf-8")
        self.config(defaultAuth="none", marker="kept")
        self.assertIn("kept", self.run_api("init"))
        self.assertIn("marker", (self.root / ".claude/api/config.json").read_text(encoding="utf-8"))
        self.assertNotEqual(before, "")

    def test_api_10_init_creates_config_and_ignore_entries(self):
        self.assertTrue((self.root / ".claude/api/config.json").is_file())
        ignored = (self.root / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".claude/api/env.local.json", ignored)
        self.assertIn(".claude/api/.last/", ignored)
        self.run_api("init")
        self.assertEqual(ignored, (self.root / ".gitignore").read_text(encoding="utf-8"))

    def test_api_11_host_status_reports_a_responding_and_a_missing_host(self):
        self.assertIn("not configured", self.run_api("host", "status", code=2))
        self.config(host={"cwd": ".", "start": [sys.executable, "-c", "pass"],
                          "healthUrl": self.base + "/", "startTimeoutSec": 5})
        self.assertIn("responding", self.run_api("host", "status"))
        self.config(host={"cwd": ".", "start": [sys.executable, "-c", "pass"],
                          "healthUrl": "http://127.0.0.1:9/", "startTimeoutSec": 5})
        self.assertIn("DOWN", self.run_api("host", "status"))


if __name__ == "__main__":
    unittest.main()
