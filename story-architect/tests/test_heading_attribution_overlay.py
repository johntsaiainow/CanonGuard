#!/usr/bin/env python3
"""Regression tests for Story Architect V0.5.2 overlay."""

import importlib.util
import json
import unittest

from private_fixture_guard import require_reports
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = (
    Path.home()
    / "StoryArchitect-Staging/Combat-Cinderella/reports"
)

spec = importlib.util.spec_from_file_location(
    "heading_attribution_overlay",
    ROOT / "heading_attribution_overlay.py",
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def load(name):
    return json.loads(
        (REPORTS / name).read_text(encoding="utf-8")
    )


class HeadingAttributionOverlayTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        require_reports(
            "canonical-scene-v044.json",
            "structural-index-v045.json",
            "chronology-evidence-graph-v051.json",
        )

        cls.canonical = load("canonical-scene-v044.json")
        cls.structural = load("structural-index-v045.json")
        cls.graph = load("chronology-evidence-graph-v051.json")
        cls.overlay = module.build_overlay(
            cls.canonical,
            cls.structural,
            cls.graph,
        )

    def test_summary(self):
        self.assertEqual(
            self.overlay["summary"],
            {
                "special_headings": 7,
                "adjacent_scene_proposals": 5,
                "unresolved_headings": 2,
                "evidence_reassignment_proposals": 2,
            },
        )

    def test_expected_scene_pairs(self):
        actual = {
            p["episode_key"]: p["canonical_scene_id"]
            for p in self.overlay["proposals"]
        }
        self.assertEqual(actual, {
            "S01E50": "S01E50-SC017",
            "S01E62": "S01E62-SC009",
            "S01E71": "S01E71-SC012",
            "S02E07": "S02E07-SC005",
            "S03E03": "S03E03-SC004",
        })

    def test_unresolved_episodes(self):
        self.assertEqual(
            {u["episode_key"] for u in self.overlay["unresolved"]},
            {"S01E38", "S01E41"},
        )

    def test_exact_reassignment_targets(self):
        changes = {
            (
                p["episode_key"],
                c["original_scene_id"],
                c["proposed_scene_id"],
            )
            for p in self.overlay["proposals"]
            for c in p["evidence_reassignments"]
        }
        self.assertEqual(changes, {
            ("S01E50", "S01E50-SC016", "S01E50-SC017"),
            ("S01E71", "S01E71-SC011", "S01E71-SC012"),
        })

    def test_existing_evidence_ids_preserved(self):
        ids = {
            e["evidence_id"]
            for e in self.graph["evidence"]
        }
        for proposal in self.overlay["proposals"]:
            for change in proposal["evidence_reassignments"]:
                self.assertIn(change["evidence_id"], ids)

    def test_no_exact_heading_override(self):
        for proposal in self.overlay["proposals"]:
            for change in proposal["evidence_reassignments"]:
                self.assertEqual(
                    change["original_attribution_basis"],
                    "SOURCE_RANGE",
                )

    def test_all_proposals_require_review(self):
        for proposal in self.overlay["proposals"]:
            self.assertFalse(proposal["verified"])
            self.assertTrue(proposal["review_required"])

    def test_safety_policy(self):
        policy = self.overlay["policy"]
        self.assertTrue(policy["read_only"])
        self.assertFalse(policy["automatic_canon_mutation"])
        self.assertFalse(policy["automatic_story_chronology"])
        self.assertFalse(policy["overlay_applied"])

    def test_deterministic_output(self):
        again = module.build_overlay(
            self.canonical,
            self.structural,
            self.graph,
        )
        self.assertEqual(self.overlay, again)

    def test_original_graph_unchanged(self):
        original = json.dumps(
            self.graph,
            ensure_ascii=False,
            sort_keys=True,
        )
        module.build_overlay(
            self.canonical,
            self.structural,
            self.graph,
        )
        self.assertEqual(
            original,
            json.dumps(
                self.graph,
                ensure_ascii=False,
                sort_keys=True,
            ),
        )


if __name__ == "__main__":
    unittest.main()
