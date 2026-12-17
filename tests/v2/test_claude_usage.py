"""Token counts from a synthetic Claude Code transcript."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "adapters"), str(ROOT / "core/scripts")]
import claude_usage
import usage


class ClaudeUsageTest(unittest.TestCase):
    def test_one_row_per_request_and_an_absent_count_stays_unknown(self):
        partial = {"requestId": "r1", "message": {"id": "m1", "usage": {"input_tokens": 1, "output_tokens": 1}}}
        final = {"requestId": "r1", "message": {"id": "m1", "usage": {"input_tokens": 5, "output_tokens": 9}}}
        other = {"message": {"id": "m2", "usage": {"input_tokens": 2, "output_tokens": -1}}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.jsonl"
            path.write_text("\n".join(["not json", json.dumps({"message": "text"})]
                                      + [json.dumps(x) for x in (partial, final, other)]), encoding="utf-8")
            rows = claude_usage.rows(path, "developer", "implement")
            self.assertEqual(claude_usage.rows(Path(folder) / "absent.jsonl", "developer", "implement"), [])
        group, = usage.aggregate(rows)
        self.assertEqual(group["requests"], 2)
        self.assertEqual(group["metrics"]["input_tokens"], {"known_sum": 7, "unknown_requests": 0})
        self.assertEqual(group["metrics"]["output_tokens"], {"known_sum": 9, "unknown_requests": 1})
        self.assertEqual(group["metrics"]["cache_read_tokens"], {"known_sum": None, "unknown_requests": 2})


if __name__ == "__main__":
    unittest.main()
