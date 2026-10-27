import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scene_indexer import parse_heading, build_scene_index


class SceneIndexerTests(unittest.TestCase):

    def test_parse_heading(self):
        heading = parse_heading(
            "**INT. 辦公區 - 晚上 20:15 至 23:48**"
        )

        self.assertEqual(heading["scene_type"], "INT")
        self.assertEqual(heading["location_raw"], "辦公區")

    def test_multiple_times_one_scene(self):
        report = {
            "schema_version": "0.4.1",
            "episodes": [{
                "episode_key": "S00E01",
                "source_path": "Season-0/S0E01.md",
                "evidence": [
                    {
                        "type": "TIME",
                        "context_type": "SCENE_HEADING",
                        "line": 137,
                        "value": "20:15",
                        "context": "**INT. 辦公區 - 晚上 20:15 至 23:48**",
                    },
                    {
                        "type": "TIME",
                        "context_type": "SCENE_HEADING",
                        "line": 137,
                        "value": "23:48",
                        "context": "**INT. 辦公區 - 晚上 20:15 至 23:48**",
                    },
                ],
            }],
        }

        index = build_scene_index(report)

        self.assertEqual(index["summary"]["scenes_indexed"], 1)
        self.assertEqual(
            index["scenes"][0]["time_candidates"],
            ["20:15", "23:48"],
        )
        self.assertFalse(index["scenes"][0]["verified"])


    def test_markdown_heading_with_bold(self):
        heading = parse_heading(
            "### **INT. E-17 主控工位 - 清晨 06:10**"
        )

        self.assertIsNotNone(heading)
        self.assertEqual(heading["scene_type"], "INT")
        self.assertEqual(
            heading["location_raw"],
            "E-17 主控工位",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
