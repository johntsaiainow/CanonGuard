import unittest
from heading_classifier import classify_heading


class Round2EMetadataTests(unittest.TestCase):

    def test_series_title(self):
        self.assertEqual(
            classify_heading("Combat Cinderella", "EPISODE_SCRIPT"),
            ("METADATA", "SERIES_TITLE", False),
        )

    def test_season_episode_label(self):
        self.assertEqual(
            classify_heading("Season 1, Episode 2", "EPISODE_SCRIPT"),
            ("METADATA", "SEASON_EPISODE_LABEL", False),
        )

    def test_orsiris_title(self):
        self.assertEqual(
            classify_heading("ORSIRIS｜車庫中的第一口氣", "EPISODE_SCRIPT"),
            ("METADATA", "BILINGUAL_TITLE", False),
        )

    def test_special_episode_title(self):
        self.assertEqual(
            classify_heading(
                "S2SP01 - 女武神大戰女妖 (Valkyrie vs. Banshee)",
                "SPECIAL_EPISODE",
            ),
            ("METADATA", "SPECIAL_EPISODE_TITLE", False),
        )

    def test_editorial_summary(self):
        self.assertEqual(
            classify_heading("本集收束重點", "EPISODE_SCRIPT"),
            ("METADATA", "EPISODE_EDITORIAL_SUMMARY", False),
        )

    def test_unknown_heading(self):
        self.assertEqual(
            classify_heading("未確認的故事標題", "EPISODE_SCRIPT"),
            ("AMBIGUOUS", "UNKNOWN_SCRIPT_HEADING", True),
        )

    def test_similar_text_not_overclassified(self):
        cases = [
            "Combat Cinderella 的秘密",
            "Season 1, Episode 2 Notes",
            "OSIRIS｜車庫中的第一口氣",
            "本集收束重點分析",
            "S2SP01 作戰場景",
        ]
        for heading in cases:
            with self.subTest(heading=heading):
                self.assertEqual(
                    classify_heading(heading, "EPISODE_SCRIPT"),
                    ("AMBIGUOUS", "UNKNOWN_SCRIPT_HEADING", True),
                )

    def test_reference_document_isolated(self):
        self.assertEqual(
            classify_heading("Combat Cinderella", "REFERENCE_DOCUMENT"),
            ("METADATA", "NON_SCRIPT_DOCUMENT", False),
        )

    def test_scene_heading_precedence(self):
        self.assertEqual(
            classify_heading(
                "SCENE 12 — Combat Cinderella",
                "EPISODE_SCRIPT",
            ),
            ("SCENE_CANDIDATE", "SCENE_HEADING", False),
        )


if __name__ == "__main__":
    unittest.main()
