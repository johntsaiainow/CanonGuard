"""CanonGuard Alpha 2 Round 2D structural heading tests."""

import unittest

from heading_classifier import classify_heading


class Round2DStructuralHeadingTests(unittest.TestCase):

    def test_preface_heading(self):
        cases = [
            "前言：乙太齒輪的床邊故事",
            "前言: 故事開始之前",
        ]
        for heading in cases:
            with self.subTest(heading=heading):
                self.assertEqual(
                    classify_heading(heading, "EPISODE_SCRIPT"),
                    ("STRUCTURAL_HEADING", "PREFACE_HEADING", True),
                )

    def test_next_chapter_preview(self):
        self.assertEqual(
            classify_heading("後續篇章", "EPISODE_SCRIPT"),
            ("STRUCTURAL_HEADING", "NEXT_CHAPTER_PREVIEW", True),
        )

    def test_teaser_section(self):
        self.assertEqual(
            classify_heading(
                "TEASER — 一個家庭，兩種戰爭哲學",
                "SPECIAL_EPISODE",
            ),
            ("STRUCTURAL_HEADING", "TEASER_SECTION", True),
        )

    def test_unknown_heading_remains_ambiguous(self):
        self.assertEqual(
            classify_heading("未知標題", "EPISODE_SCRIPT"),
            ("AMBIGUOUS", "UNKNOWN_SCRIPT_HEADING", True),
        )

    def test_reference_document_is_not_reclassified(self):
        self.assertEqual(
            classify_heading(
                "TEASER — 一個家庭，兩種戰爭哲學",
                "REFERENCE_DOCUMENT",
            ),
            ("METADATA", "NON_SCRIPT_DOCUMENT", False),
        )

    def test_similar_but_unmatched_text(self):
        cases = [
            "前言之外的故事",
            "後續篇章分析",
            "TEASERBOARD — Design Notes",
        ]
        for heading in cases:
            with self.subTest(heading=heading):
                self.assertEqual(
                    classify_heading(heading, "EPISODE_SCRIPT"),
                    ("AMBIGUOUS", "UNKNOWN_SCRIPT_HEADING", True),
                )


if __name__ == "__main__":
    unittest.main()
