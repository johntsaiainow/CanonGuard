"""Tests for Story Architect V0.4.5."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from structural_index import build_index, classify_heading, scan_headings


class StructuralIndexTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.relative = "Season-1/S1E01.md"
        self.source = self.root / self.relative
        self.source.parent.mkdir(parents=True)

        self.inventory = {
            "episodes": [{
                "key": "S01E01",
                "path": self.relative,
            }]
        }

    def test_classification(self):
        cases = [
            ("第一幕：開始", 2, "ACT"),
            ("ACT II — Battle", 2, "ACT"),
            ("第一章：回憶", 2, "CHAPTER"),
            ("PROLOGUE", 2, "PROLOGUE"),
            ("尾聲：歸途", 2, "EPILOGUE"),
            ("COLD OPEN — Space", 2, "SEGMENT"),
            ("SCENE 4 — Garage", 3, "SCENE_HEADING"),
            ("INT. Garage", 4, "SLUGLINE"),
            ("正式閱讀順序", 2, "METADATA"),
            ("暫定樂章", 2, "OUTLINE"),
            ("Version II: Ballad", 3, "VERSION"),
            ("上午｜車庫", 2, "SECTION"),
        ]

        for title, level, expected in cases:
            with self.subTest(title=title):
                self.assertEqual(
                    classify_heading(title, level), expected
                )

    def test_fenced_code_not_a_heading(self):
        text = (
            "# Episode\n"
            "```markdown\n"
            "## Fake Heading\n"
            "```\n"
            "## Real Heading\n"
        )

        headings = list(scan_headings(text))

        self.assertEqual(len(headings), 2)
        self.assertEqual(headings[1][3], "Real Heading")

    def test_document_root_and_hierarchy(self):
        self.source.write_text(
            "# Episode\n"
            "## ACT I\n"
            "### SCENE 1 — Garage\n"
            "#### INT. Garage\n",
            encoding="utf-8",
        )

        canonical = {
            "scenes": [{
                "scene_id": "stable-scene-001",
                "episode_key": "S01E01",
                "source_path": self.relative,
                "source_line": 4,
            }]
        }

        result = build_index(
            self.root, self.inventory, canonical
        )

        self.assertEqual(result["summary"]["document_roots"], 1)
        self.assertEqual(
            result["summary"]["canonical_scenes_linked"], 1
        )

        nodes = result["nodes"]

        self.assertEqual(nodes[0]["node_type"], "DOCUMENT")
        self.assertEqual(nodes[2]["node_type"], "ACT")
        self.assertEqual(nodes[3]["node_type"], "SCENE_HEADING")
        self.assertEqual(nodes[4]["node_type"], "SLUGLINE")

        self.assertEqual(
            nodes[4]["parent_id"], nodes[3]["node_id"]
        )

        self.assertEqual(
            result["scene_links"][0]["scene_id"],
            "stable-scene-001",
        )
        self.assertEqual(
            result["scene_links"][0]["relation"],
            "HEADING_OF",
        )

    def test_outline_isolation(self):
        self.source.write_text(
            "# Episode\n"
            "## 暫定樂章\n"
            "### I — 軌道上的寂靜\n"
            "### II — 地面還有人\n",
            encoding="utf-8",
        )

        result = build_index(
            self.root, self.inventory, {"scenes": []}
        )

        kinds = [n["node_type"] for n in result["nodes"]]

        self.assertEqual(kinds.count("OUTLINE"), 3)
        self.assertEqual(len(result["scene_links"]), 0)

    def test_title_only_document(self):
        self.source.write_text(
            "# Episode\n", encoding="utf-8"
        )

        result = build_index(
            self.root, self.inventory, {"scenes": []}
        )

        self.assertEqual(len(result["nodes"]), 2)
        self.assertEqual(
            result["diagnostics"][0]["issue_code"],
            "DOCUMENT_TITLE_ONLY",
        )


if __name__ == "__main__":
    unittest.main()
