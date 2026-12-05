from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/scripts"))
import runtime as rt

PROPOSALS = ROOT / "docs/v2/proposals"


def load(name):
    return json.loads((PROPOSALS / name).read_text(encoding="utf-8"))


class E15ProposalTest(unittest.TestCase):
    def test_examples_match_the_proposed_schemas(self):
        for kind in ("config", "lock"):
            rt.validate(load(f"examples/{kind}.json"), load(f"e15-{kind}.schema.json"))

    def test_ranges_and_credential_sources_are_rejected(self):
        schema = load("e15-config.schema.json")
        for key, value in (("version", "^2.1"), ("version", "latest"),
                           ("source", "https://user:pw@example.invalid/x"),
                           ("source", "git://example.invalid/x")):
            document = load("examples/config.json")
            document["framework"][key] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                rt.validate(document, schema)
