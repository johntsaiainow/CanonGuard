"""CanonGuard Alpha 2 frozen Golden Dataset regression tests.

Read-only evaluation. No manuscript access or canon promotion.
The private adjudication worksheet is intentionally external to Git.
"""

import csv
import hashlib
import os
import unittest
from collections import Counter
from pathlib import Path

from document_classifier import classify_document
from heading_classifier import classify_heading


EXPECTED_SHA256 = (
    "4a5817410e84ce4c417916c5f3b47b6791b0f1b563751d25a98bf8a2cb754f7c"
)

EXPECTED_ERRORS = {
    "G019", "G026", "G027", "G028", "G029", "G030",
    "G031", "G032", "G036", "G043", "G044", "G052",
}

CLASSES = {
    "SCENE_CANDIDATE",
    "STRUCTURAL_HEADING",
    "METADATA",
    "AMBIGUOUS",
}


def load_gold():
    path = Path(
        os.environ.get(
            "CANONGUARD_GOLD_TSV",
            str(
                Path.home()
                / "CanonGuard-alpha2-adjudication-batch7.tsv"
            ),
        )
    )

    if not path.is_file():
        raise unittest.SkipTest(
            "Private Golden Dataset unavailable; "
            "set CANONGUARD_GOLD_TSV to its location"
        )

    raw = path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()

    if actual_sha != EXPECTED_SHA256:
        raise AssertionError(
            "Golden Dataset SHA256 mismatch: "
            f"{actual_sha}"
        )

    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))

    if len(rows) != 56:
        raise AssertionError("Expected 56 Golden Dataset records")

    return rows


class Alpha2GoldenRegressionTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rows = load_gold()

    def test_gold_dataset_integrity(self):
        self.assertEqual(
            [r["id"] for r in self.rows],
            [f"G{i:03d}" for i in range(1, 57)],
        )

        for row in self.rows:
            self.assertEqual(
                row["adjudication_status"],
                "CONFIRMED",
            )
            self.assertIn(row["expected_class"], CLASSES)
            self.assertIn(row["predicted_class"], CLASSES)
            self.assertTrue(row["evidence_lines"].strip())

    def test_historical_baseline_record(self):
        """Preserve the historical 44/56 baseline in the frozen TSV."""
        correct = sum(
            row["predicted_class"] == row["expected_class"]
            for row in self.rows
        )
        errors = {
            row["id"]
            for row in self.rows
            if row["predicted_class"] != row["expected_class"]
        }

        self.assertEqual(correct, 44)
        self.assertEqual(errors, EXPECTED_ERRORS)

    def test_no_regression_from_baseline(self):
        """Previously correct Gold cases must remain correct."""
        regressions = []
        correct = 0

        for row in self.rows:
            doc_type, _, _ = classify_document(
                row["source_path"]
            )
            actual, _, _ = classify_heading(
                row["heading"], doc_type
            )

            if actual == row["expected_class"]:
                correct += 1
            elif row["id"] not in EXPECTED_ERRORS:
                regressions.append(
                    (row["id"], row["expected_class"], actual)
                )

        self.assertEqual(regressions, [])
        self.assertGreaterEqual(correct, 44)

    def test_unknown_heading_still_requires_review(self):
        actual, rule, review = classify_heading(
            "完全未知的自訂標題",
            "EPISODE_SCRIPT",
        )

        self.assertEqual(actual, "AMBIGUOUS")
        self.assertEqual(rule, "UNKNOWN_SCRIPT_HEADING")
        self.assertTrue(review)


if __name__ == "__main__":
    unittest.main()
