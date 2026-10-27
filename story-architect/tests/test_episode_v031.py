import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from episode_resolver import scan


class EpisodeV031Tests(unittest.TestCase):

    def test_document_classification(self):
        samples = {
            "Season--1/S-1E01 - Prologue.md": "# Prologue",
            "Season-1/S1E01 - Opening.md": "# Opening",
            "Season-1/S1E75 - Finale.md": "# Finale",
            "Season-1/S1 - 故事大綱 E01-E75.md": "# Outline",
            "Season-1/Planning/S1 - E75與E01同夜校對.md": "# Notes",
            "Season-2/S2SP01 - Special.md": "# Special",
            "Season-2/S2Ex+1 - Epilogue.md": "# Epilogue",
            "Season-1/S1 - 日曆時間線.md": "# Timeline",
        }

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            for name, content in samples.items():
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")

            report = scan(root)
            summary = report["summary"]

            self.assertEqual(summary["episode_files"], 3)
            self.assertEqual(summary["special_files"], 1)
            self.assertEqual(summary["extra_files"], 1)
            self.assertEqual(summary["duplicate_episode_keys"], 0)
            self.assertEqual(summary["unclassified_in_season_dirs"], 0)

            self.assertEqual(
                summary["document_counts"],
                {
                    "EXTRA": 1,
                    "OUTLINE": 1,
                    "PLANNING": 1,
                    "SPECIAL": 1,
                    "TIMELINE": 1,
                },
            )

            keys = {e["key"] for e in report["episodes"]}
            self.assertEqual(
                keys,
                {"SNEG01E01", "S01E01", "S01E75"},
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
