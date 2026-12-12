from pathlib import Path
from unittest import mock
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import runner

IMAGE = "registry.example.invalid/test@sha256:" + "a" * 64


class DockerRunnerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.calls = []

    def spec(self, **changes):
        return runner.RunSpec(**{"argv": ("python", "-m", "unittest"), "image": IMAGE,
                                 "workdir": self.work, **changes})

    def docker(self, ok=True):
        def execute(argv, timeout, spec):
            self.calls.append(argv)
            if argv[1] == "info":
                return {"exit_code": 0 if ok else 1, "output": "29.0"}
            return {"exit_code": 0, "output": "ran"}
        return runner.DockerRunner("docker", execute)

    def test_command_has_fixed_hardening_and_no_caller_controlled_flag(self):
        command = self.docker().command(self.spec())
        text = " ".join(command)
        for flag in ("--network none", "--read-only", "--cap-drop ALL", "no-new-privileges",
                     "--pids-limit 256", "--user 65534:65534", "--pull never"):
            self.assertIn(flag, text)
        for forbidden in ("--privileged", "docker.sock", "--volume", "-v ", "--net host", "--env-file",
                          "--device", "--cap-add"):
            self.assertNotIn(forbidden, text)
        self.assertEqual(sum(1 for c in command if c == "--mount"), 1)
        self.assertEqual(command[-3:], ["python", "-m", "unittest"])
        self.assertEqual(command[command.index(IMAGE) - 1], "HOME=/tmp")

    def test_spec_rejects_unpinned_images_bad_argv_and_limits(self):
        for changes in ({"image": "alpine:latest"}, {"image": "alpine@sha256:abc"}, {"argv": ()},
                        {"argv": ("ok", "")}, {"argv": "python"}, {"timeout": 0}, {"memory_mb": 99999},
                        {"cpus": 64}, {"workdir": self.work / "missing"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.docker().command(self.spec(**changes))

    def test_missing_or_dead_docker_fails_closed_without_running_anything(self):
        with mock.patch.object(runner.shutil, "which", return_value=None):
            ok, why = self.docker().available()
            self.assertFalse(ok)
            self.assertIn("not on PATH", why)
            with self.assertRaises(runner.RunnerUnavailable):
                self.docker().run(self.spec())
        with mock.patch.object(runner.shutil, "which", return_value="docker"):
            with self.assertRaisesRegex(runner.RunnerUnavailable, "daemon"):
                self.docker(ok=False).run(self.spec())
        self.assertTrue(all(c[1] == "info" for c in self.calls))

    def test_run_reports_only_the_isolation_the_runner_enforced(self):
        with mock.patch.object(runner.shutil, "which", return_value="docker"):
            result = self.docker().run(self.spec())
        self.assertEqual((result["exit_code"], result["network"], result["privileged"],
                          result["docker_socket"]), (0, "none", False, False))
        self.assertEqual(self.calls[-1][1], "run")

    def test_output_over_the_cap_keeps_the_last_line_and_marks_the_cut(self):
        data = b"first line\n" + b"x" * runner.MAX_OUTPUT + b"\nlast line"
        result = runner.captured(1, data)
        self.assertEqual(len(result["output"]), runner.MAX_OUTPUT)
        self.assertTrue(result["output"].endswith("\nlast line"))
        self.assertNotIn("first line", result["output"])
        self.assertEqual((result["exit_code"], result["truncated"]), (1, True))
        self.assertEqual(runner.captured(0, b"short"), {"exit_code": 0, "output": "short"})


if __name__ == "__main__":
    unittest.main()
