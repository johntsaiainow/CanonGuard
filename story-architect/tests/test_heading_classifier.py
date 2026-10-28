"""Regression tests for CanonGuard Alpha 2 classifiers."""

import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from heading_classifier import classify_heading, classify_index
from document_classifier import classify_document


class HeadingClassifierTests(unittest.TestCase):

    def test_known_heading_patterns(self):
        cases = {
            "SCENE 1": "SCENE_CANDIDATE",
            "SCENE 02 — 柯家客廳": "SCENE_CANDIDATE",
            "SCENE — 柯家客廳": "SCENE_CANDIDATE",
            "INT. E-17 主控工位": "SCENE_CANDIDATE",
            "EXT. E-17 外圍跑道": "SCENE_CANDIDATE",
            "ACT I — 出動": "STRUCTURAL_HEADING",
            "第一幕：泥板上的夜眼": "STRUCTURAL_HEADING",
            "第一章 — 這是約會": "STRUCTURAL_HEADING",
            "COLD OPEN — 再五分鐘": "STRUCTURAL_HEADING",
            "EPILOGUE — 尾聲": "STRUCTURAL_HEADING",
            "POST-CREDITS — 彩蛋": "STRUCTURAL_HEADING",
            "REWIND — 回到現代": "STRUCTURAL_HEADING",
            "END OF EPISODE": "STRUCTURAL_HEADING",
            "S0E01 - 鐵與塵": "METADATA",
        }

        for heading, expected in cases.items():
            with self.subTest(heading=heading):
                actual, _, _ = classify_heading(
                    heading, "EPISODE_SCRIPT"
                )
                self.assertEqual(actual, expected)

    def test_reference_document_is_not_scene(self):
        actual, rule, review = classify_heading(
            "SCENE 01",
            "REFERENCE_DOCUMENT"
        )
        self.assertEqual(actual, "METADATA")
        self.assertEqual(rule, "NON_SCRIPT_DOCUMENT")
        self.assertFalse(review)

    def test_unknown_heading_requires_review(self):
        actual, _, review = classify_heading(
            "未知標題",
            "EPISODE_SCRIPT"
        )
        self.assertEqual(actual, "AMBIGUOUS")
        self.assertTrue(review)

    def test_document_types(self):
        cases = {
            "Season-1/S1E01 - Test.md": "EPISODE_SCRIPT",
            "Season--1/S-1E01 - Test.md": "EPISODE_SCRIPT",
            "Season-2/S2SP01 - Test.md": "SPECIAL_EPISODE",
            "Season-2/S2Ex+1 - Test.md": "SPECIAL_EPISODE",
            "Season-1/S1 - Structural Outline.md": "EPISODE_OUTLINE",
            "Season-1/Planning/notes.md": "PLANNING_DOCUMENT",
            "Characters/Carrie.md": "REFERENCE_DOCUMENT",
        }

        for path, expected in cases.items():
            with self.subTest(path=path):
                actual, _, _ = classify_document(path)
                self.assertEqual(actual, expected)

    def test_unsupported_encoding_is_excluded(self):
        report = {
            "files": [{
                "source_path": "Season-1/S1E01.md",
                "source_sha256": "abc",
                "status": "UNSUPPORTED_ENCODING",
                "segments": [],
            }]
        }

        result = classify_index(report)
        self.assertEqual(result["headings"], [])


if __name__ == "__main__":
    unittest.main()
