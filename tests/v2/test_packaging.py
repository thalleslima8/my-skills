from pathlib import Path
import json
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import runtime as rt


class PackagingAndExamplesTest(unittest.TestCase):
    def test_entry_point_and_package_layout_are_declared(self):
        doc = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(doc["project"]["scripts"], {"ai-dev": "cli.ai_dev:main"})
        self.assertEqual(doc["project"]["dependencies"], [])
        self.assertEqual(doc["tool"]["setuptools"]["package-dir"]["ai_dev_runtime"], "core/scripts")
        for folder in doc["tool"]["setuptools"]["package-dir"].values():
            self.assertTrue((ROOT / folder).is_dir())

    def test_published_examples_match_the_schemas(self):
        from cli import project
        sys.path.insert(0, str(ROOT))
        for kind, check in (("config", project.validate_config), ("lock", project.validate_lock)):
            check(json.loads((ROOT / f"docs/v2/examples/{kind}.json").read_text(encoding="utf-8")),
                  ROOT / "core")
