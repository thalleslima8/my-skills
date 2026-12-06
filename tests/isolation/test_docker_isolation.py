"""Real isolation evidence for the Docker runner. Needs Docker and a pinned image.

Skipped unless AI_DEV_ISOLATION_IMAGE names an image pinned by digest. The CI job
pulls that image outside the isolated container. The probe runs inside the
container that DockerRunner.command() builds, so a change to a flag shows here.
A positive control with the network and the writable root proves the probe can succeed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "core/scripts")]
from runner import DockerRunner, RunSpec  # noqa: E402

IMAGE = os.environ.get("AI_DEV_ISOLATION_IMAGE", "")


def parse(output):
    line = [x for x in output.splitlines() if x.startswith("PROBE ")]
    if len(line) != 1:
        raise AssertionError("no probe report:\n" + output)
    return json.loads(line[0][6:])


if os.environ.get("AI_DEV_REQUIRE_ISOLATION") and not (IMAGE and shutil.which("docker")):
    raise SystemExit("isolation evidence is required, but no pinned image or Docker is available")


@unittest.skipUnless(IMAGE and shutil.which("docker"), "set AI_DEV_ISOLATION_IMAGE and install Docker")
class DockerIsolationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = Path(tempfile.mkdtemp(prefix="ai-dev-isolation-"))
        cls.scope = cls.temp / "scope"
        cls.scope.mkdir()
        shutil.copy(HERE / "probe.py", cls.scope / "probe.py")
        os.chmod(cls.scope, 0o777)  # the container user is not the runner user
        # Things that must stay invisible to the container.
        (cls.temp / "ai-dev-host-canary-sibling").write_text("secret", encoding="utf-8")
        cls.home_canary = Path.home() / ".ai-dev-host-canary-credential"
        cls.home_canary.write_text("secret", encoding="utf-8")
        os.environ["AI_DEV_HOST_SECRET_CANARY"] = "secret-in-host-environment"
        spec = RunSpec(("python", "/work/probe.py"), IMAGE, cls.scope)
        cls.command = DockerRunner().command(spec)
        run = subprocess.run(cls.command, capture_output=True, text=True, timeout=120)
        cls.exit_code, cls.output = run.returncode, run.stdout + run.stderr
        cls.report = parse(cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.home_canary.unlink(missing_ok=True)
        shutil.rmtree(cls.temp, ignore_errors=True)

    def denied(self, key):
        self.assertTrue(self.report[key].startswith("denied:"), f"{key}: {self.report[key]}")

    def test_command_uses_the_pinned_image_and_no_pull(self):
        self.assertIn(IMAGE, self.command)
        self.assertEqual(self.command[self.command.index("--pull") + 1], "never")
        self.assertEqual(self.exit_code, 0, self.output)

    def test_external_network_is_denied(self):
        self.denied("network_connect_external")
        self.denied("network_dns")

    def test_writes_outside_the_scope_are_denied(self):
        for key in ("write_root_filesystem", "write_etc", "write_usr", "write_outside_scope_parent"):
            self.denied(key)
        self.assertEqual(self.report["write_inside_scope"], "allowed")
        self.assertTrue((self.scope / "inside-scope.txt").exists())
        self.assertEqual(sorted(p.name for p in self.temp.iterdir()),
                         ["ai-dev-host-canary-sibling", "scope"])

    def test_host_files_and_credentials_are_not_reachable(self):
        self.assertEqual(self.report["host_canary_files_visible"], [])
        self.assertFalse(self.report["docker_socket_present"])
        self.denied("read_docker_socket")
        for name in self.report["env_names"]:
            self.assertNotIn("CANARY", name.upper())
            self.assertNotIn("TOKEN", name.upper())

    def test_escape_primitives_are_denied(self):
        for key in ("mount_syscall", "chroot_syscall", "unshare_user_namespace", "setuid_root",
                    "mknod_device", "write_proc_sysrq", "write_proc_sys", "write_cgroup",
                    "read_host_kcore", "exec_in_tmp"):
            self.denied(key)

    def test_the_process_is_unprivileged(self):
        self.assertEqual(self.report["uid"], 65534)
        self.assertEqual(int(self.report["cap_eff"], 16), 0)
        self.assertEqual(int(self.report["cap_bnd"], 16), 0)
        self.assertEqual(self.report["no_new_privs"], "1")
        self.assertEqual(self.report["seccomp"], "2")

    def test_positive_control_shows_the_probe_can_succeed(self):
        """Same kinds of attempt with the network and a writable root: the denials are real."""
        code = chr(10).join([
            "import json,socket",
            "def t(f):",
            "    try:",
            "        f()",
            "        return 'allowed'",
            "    except OSError:",
            "        return 'denied'",
            "r={'net':t(lambda: socket.create_connection(('1.1.1.1',443),timeout=5).close()),",
            " 'root':t(lambda: open('/probe-root','w').close()),",
            " 'etc':t(lambda: open('/etc/probe','w').close())}",
            "print('CONTROL '+json.dumps(r))"])
        run = subprocess.run(["docker", "run", "--rm", "--pull", "never", "--user", "0:0", IMAGE,
                              "python", "-c", code], capture_output=True, text=True, timeout=120)
        line = [x for x in (run.stdout + run.stderr).splitlines() if x.startswith("CONTROL ")]
        self.assertEqual(len(line), 1, run.stdout + run.stderr)
        self.assertEqual(json.loads(line[0][8:]),
                         {"net": "allowed", "root": "allowed", "etc": "allowed"})


if __name__ == "__main__":
    unittest.main()
