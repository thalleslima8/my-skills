from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "core/scripts")]
import parity


def row(identifier="SYN-01", status="partial", native="no"):
    return {"id": identifier, "status": status, "native": native}


def verdict(identifier="SYN-01", value="confirmed-partial", native="no", note="-"):
    return {"id": identifier, "verdict": value, "native": native, "reviewer": "R1",
            "legacy_evidence": "plugins/legacy.md:1", "v2_evidence": "core/v2.py:1", "note": note}


class ParityTest(unittest.TestCase):
    def test_matrix_is_traceable_and_current(self):
        rows = parity.load()
        self.assertEqual(parity.errors(rows), [])
        self.assertEqual((ROOT / "docs/v2/parity.md").read_text(encoding="utf-8"),
                         parity.render(rows))

    def test_every_row_has_one_independent_verdict(self):
        rows, verdicts = parity.load(), parity.load_review()
        self.assertEqual(sorted(v["id"] for v in verdicts), sorted(r["id"] for r in rows))
        self.assertEqual(parity.review_errors(rows, verdicts), [])

    def test_counts_quoted_in_the_docs_match_the_matrix(self):
        found = parity.counts(parity.load())
        total = found["total"]
        summary = (f"{found['missing']} missing, {found['partial']} partial, "
                   f"{found['equivalent-unverified']} equivalent-unverified, "
                   f"{found['verified']} verified; {found['native-required']} native-required")
        quoted = {
            "docs/v2/backlog.md": [f"Independent review of the {total} rows: {summary}."],
            "docs/v2/status.md": [f"{total}-obligation matrix (`parity.md`): {summary}",
                                  f"the {found['native-required']} native-required parity rows"],
            "docs/v2/open-obligations.md": [
                f"{found['missing']} of the {total} rows are marked `missing`",
                f"{found['no-evaluation']} of the {total} rows have no evaluation yet"],
        }
        for path, phrases in quoted.items():
            text = (ROOT / path).read_text(encoding="utf-8")
            for phrase in phrases:
                with self.subTest(path=path, phrase=phrase):
                    self.assertIn(phrase, text)


class ReviewVerdictTest(unittest.TestCase):
    def test_a_matching_verdict_is_accepted(self):
        self.assertEqual(parity.review_errors([row()], [verdict()]), [])
        self.assertEqual(parity.review_errors(
            [row(status="equivalent-unverified")],
            [verdict(value="status-corrected:equivalent-unverified")]), [])
        self.assertEqual(parity.review_errors([row(status="missing")], [verdict(value="gap")]), [])

    def test_a_row_without_a_verdict_is_refused(self):
        self.assertEqual(parity.review_errors([row()], []),
                         ["SYN-01: no independent verdict in evals/parity/review.txt"])

    def test_a_verified_row_without_a_verdict_is_refused(self):
        self.assertIn("SYN-01: no independent verdict in evals/parity/review.txt",
                      parity.review_errors([row(status="verified")], []))

    def test_a_verdict_for_an_unknown_or_repeated_id_is_refused(self):
        found = parity.review_errors([row()], [verdict(), verdict(), verdict("SYN-99")])
        self.assertIn("duplicate verdict: SYN-01", found)
        self.assertIn("SYN-99: verdict for an unknown obligation", found)

    def test_a_status_that_differs_from_the_verdict_is_refused(self):
        cases = [("partial", "gap", "-"), ("partial", "status-corrected:equivalent-unverified", "-"),
                 ("equivalent-unverified", "confirmed-partial", "-"),
                 ("verified", "confirmed-partial", "-"),
                 ("verified", "gap", "citation corrected. wrong test cited")]
        for status, value, note in cases:
            with self.subTest(status=status, verdict=value):
                found = parity.review_errors([row(status=status)], [verdict(value=value, note=note)])
                self.assertEqual(found, [f"SYN-01: status {status} does not match verdict {value}"])

    def test_a_corrected_citation_keeps_a_gap_partial(self):
        self.assertEqual(parity.review_errors(
            [row()], [verdict(value="gap", note="citation corrected. wrong test cited")]), [])

    def test_an_unknown_verdict_native_mismatch_or_missing_evidence_is_refused(self):
        bad = {**verdict(value="looks-fine", native="yes"), "reviewer": "me", "v2_evidence": ""}
        self.assertEqual(parity.review_errors([row()], [bad]), [
            "SYN-01: unknown verdict", "SYN-01: native marker does not match the verdict",
            "SYN-01: verdict has no reviewer slice", "SYN-01: verdict has no evidence"])


class NativeMarkerTest(unittest.TestCase):
    def setUp(self):
        self.rows = parity.load()
        self.verified = next(r for r in self.rows if r["enforcement"] == "code"
                             and r["evaluation"] != "-")

    def problems(self, **change):
        changed = {**self.verified, **change}
        rows = [changed if r is self.verified else r for r in self.rows]
        return [e for e in parity.errors(rows) if e.startswith(changed["id"] + ":")]

    def test_a_native_required_row_cannot_be_verified(self):
        self.assertIn(self.verified["id"] + ": a native-required obligation cannot be verified"
                      " without native evidence", self.problems(status="verified", native="yes"))

    def test_an_unknown_native_marker_is_refused(self):
        self.assertIn(self.verified["id"] + ": unknown native marker", self.problems(native="maybe"))

    def test_the_render_shows_the_native_column_and_count(self):
        text = parity.render(self.rows)
        self.assertIn(f"Native-required: {parity.counts(self.rows)['native-required']}.", text)
        self.assertIn("| Status | Native |", text)


if __name__ == "__main__":
    unittest.main()
