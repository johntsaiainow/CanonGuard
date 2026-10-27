import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chronology_resolver import classify_evidence, extract_evidence


class ChronologyClassificationTests(unittest.TestCase):

    def test_scene_heading(self):
        self.assertEqual(
            classify_evidence(
                "**INT. SECTOR M 工業環帶第七層 - 清晨 05:40**",
                "TIME",
            ),
            "SCENE_HEADING",
        )

    def test_schedule_reference(self):
        self.assertEqual(
            classify_evidence(
                "> Sunday, 08:00 – UC Westside",
                "TIME",
            ),
            "SCHEDULE_REFERENCE",
        )

    def test_standalone_timestamp(self):
        self.assertEqual(
            classify_evidence("07:59。", "TIME"),
            "STANDALONE_TIMESTAMP",
        )

    def test_narrative_reference(self):
        self.assertEqual(
            classify_evidence(
                "卻不顯示他昨晚 **02:10** 才離開。",
                "TIME",
            ),
            "NARRATIVE_REFERENCE",
        )


    def test_two_times_in_one_scene_heading(self):
        evidence = extract_evidence(
            "**INT. 辦公區 - 晚上 20:15 至 23:48**"
        )

        self.assertEqual(
            [e["value"] for e in evidence],
            ["20:15", "23:48"],
        )
        self.assertTrue(
            all(
                e["context_type"] == "SCENE_HEADING"
                for e in evidence
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
