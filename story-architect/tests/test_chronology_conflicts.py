#!/usr/bin/env python3
"""Regression tests for Story Architect V0.5.2 conflict candidates."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location(
    "chronology_conflicts",
    ROOT / "chronology_conflicts.py",
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def evidence(eid, kind, value, line, context_type):
    return {
        "evidence_id": eid,
        "type": kind,
        "value": value,
        "line": line,
        "context_type": context_type,
    }


def graph(items):
    return {
        "evidence": items,
        "scene_evidence_links": [
            {
                "evidence_id": item["evidence_id"],
                "scene_id": "S01E01-SC001",
            }
            for item in items
        ],
    }


class ChronologyConflictTests(unittest.TestCase):

    def test_single_time_no_candidate(self):
        result = module.analyze(graph([
            evidence("e1", "TIME", "12:00", 10, "SCENE_HEADING"),
        ]))
        self.assertEqual(result["summary"]["candidate_count"], 0)

    def test_multiple_heading_times_are_candidates(self):
        result = module.analyze(graph([
            evidence("e1", "TIME", "12:00", 10, "SCENE_HEADING"),
            evidence("e2", "TIME", "15:00", 10, "SCENE_HEADING"),
        ]))
        codes = {c["code"] for c in result["candidates"]}
        self.assertIn("HEADING_MULTI_TIME", codes)

    def test_date_variation_requires_review(self):
        result = module.analyze(graph([
            evidence("e1", "DATE", "2024-09-12", 10, "NARRATIVE_REFERENCE"),
            evidence("e2", "DATE", "2024-09-29", 20, "NARRATIVE_REFERENCE"),
        ]))
        candidates = result["candidates"]
        self.assertEqual(len(candidates), 1)
        self.assertEqual(
            candidates[0]["code"],
            "SCENE_DATE_REFERENCE_VARIATION",
        )
        self.assertTrue(candidates[0]["review_required"])
        self.assertFalse(candidates[0]["verified"])

    def test_evidence_ids_preserved(self):
        result = module.analyze(graph([
            evidence("e1", "TIME", "12:00", 10, "SCENE_HEADING"),
            evidence("e2", "TIME", "13:00", 20, "NARRATIVE_REFERENCE"),
        ]))
        self.assertEqual(
            result["candidates"][0]["evidence_ids"],
            ["e1", "e2"],
        )

    def test_no_automatic_chronology_or_canon_mutation(self):
        result = module.analyze(graph([]))
        policy = result["policy"]
        self.assertTrue(policy["read_only"])
        self.assertFalse(policy["automatic_story_chronology"])
        self.assertFalse(policy["automatic_canon_mutation"])
        self.assertFalse(policy["candidates_are_confirmed_conflicts"])


if __name__ == "__main__":
    unittest.main()
