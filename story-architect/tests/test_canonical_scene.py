"""Regression tests for Story Architect V0.4.4."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from canonical_scene import build_index


class CanonicalSceneTests(unittest.TestCase):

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

    def old_scene(self, scene_id, line):
        return {
            "scene_id": scene_id,
            "episode_key": "S01E01",
            "source_path": self.relative,
            "source_line": line,
            "heading_raw": "#### INT. Garage",
            "scene_type": "INT_EXT",
            "verified": False,
        }

    def test_adjacent_pair_preserves_id(self):
        self.source.write_text(
            "### SCENE 1 — Garage\n"
            "#### INT. Garage\n",
            encoding="utf-8",
        )

        existing = {"scenes": [self.old_scene("scene-001", 2)]}
        result = build_index(self.root, self.inventory, existing)

        scene = result["scenes"][0]

        self.assertEqual(scene["scene_id"], "scene-001")
        self.assertEqual(scene["canonical_status"], "AUTO_PAIRED")
        self.assertEqual(len(scene["heading_evidence"]), 2)
        self.assertEqual(
            scene["heading_evidence"][0]["scene_number"], 1
        )
        self.assertEqual(result["candidate_nodes"], [])

    def test_unmatched_numbered_remains_candidate(self):
        self.source.write_text(
            "### SCENE 1 — Garage\n"
            "\n"
            "\n"
            "Some dialogue.\n",
            encoding="utf-8",
        )

        result = build_index(
            self.root, self.inventory, {"scenes": []}
        )

        self.assertEqual(len(result["scenes"]), 0)
        self.assertEqual(len(result["candidate_nodes"]), 1)
        self.assertEqual(
            result["candidate_nodes"][0]["canonical_status"],
            "REVIEW_REQUIRED",
        )
        self.assertFalse(result["candidate_nodes"][0]["verified"])

    def test_existing_only_scene_is_preserved(self):
        self.source.write_text(
            "#### INT. Garage\n",
            encoding="utf-8",
        )

        existing = {"scenes": [self.old_scene("scene-001", 1)]}
        result = build_index(self.root, self.inventory, existing)

        self.assertEqual(
            result["scenes"][0]["canonical_status"],
            "EXISTING_ONLY",
        )
        self.assertEqual(
            result["scenes"][0]["heading_evidence"][0]["kind"],
            "INT_EXT",
        )

    def test_number_gap_is_diagnostic_only(self):
        self.source.write_text(
            "### SCENE 3 — Kitchen\n"
            "#### INT. Kitchen\n"
            "### SCENE 5 — Dining\n"
            "#### INT. Dining\n",
            encoding="utf-8",
        )

        result = build_index(
            self.root, self.inventory, {"scenes": []}
        )

        self.assertEqual(len(result["diagnostics"]), 1)
        self.assertEqual(
            result["diagnostics"][0]["missing_numbers"], [4]
        )
        self.assertEqual(len(result["candidate_nodes"]), 2)

    def test_duplicate_existing_ids_rejected(self):
        self.source.write_text(
            "#### INT. Garage\n",
            encoding="utf-8",
        )

        existing = {
            "scenes": [
                self.old_scene("duplicate", 1),
                self.old_scene("duplicate", 1),
            ]
        }

        with self.assertRaises(ValueError):
            build_index(self.root, self.inventory, existing)


if __name__ == "__main__":
    unittest.main()
