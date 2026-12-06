from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core/scripts")]
import usage


def row(request, stage, role="reviewer", **counts):
    base = dict(provider="example", request_id=request, role=role, stage=stage,
                input_tokens=100, cache_read_tokens=50, cache_write_tokens=0, output_tokens=10)
    return {**base, **counts}


class UsageCompareTest(unittest.TestCase):
    def test_calls_context_and_review_gates_are_compared_per_stage(self):
        old = usage.aggregate([row("1", "full-gate"), row("2", "full-gate"), row("3", "assess-change")])
        new = usage.aggregate([row("4", "full-gate", input_tokens=300), row("5", "assess-change"),
                               row("6", "assess-change")])
        result = {r["stage"]: r for r in usage.compare_versions(old, new)}
        self.assertEqual(result["full-gate"]["calls"], [2, 1])
        self.assertEqual(result["full-gate"]["calls_delta"], -1)
        self.assertEqual(result["full-gate"]["context_tokens"], [300, 350])
        self.assertEqual(result["full-gate"]["review_gate_calls"], [2, 1])
        self.assertIsNone(result["assess-change"]["review_gate_calls"])
        self.assertEqual(result["assess-change"]["calls_delta"], 1)

    def test_an_unknown_count_gives_no_difference_and_is_never_zero(self):
        old = usage.aggregate([row("1", "full-gate")])
        new = usage.aggregate([row("2", "full-gate", cache_read_tokens=None)])
        result = usage.compare_versions(old, new)[0]
        self.assertEqual(result["context_tokens"], [150, None])
        self.assertIsNone(result["context_delta"])

    def test_a_stage_that_exists_in_one_version_only_shows_as_added_or_removed(self):
        old = usage.aggregate([row("1", "polish", role="developer")])
        new = usage.aggregate([])
        result = usage.compare_versions(old, new)[0]
        self.assertEqual((result["calls"], result["calls_delta"]), ([1, 0], -1))


if __name__ == "__main__":
    unittest.main()
