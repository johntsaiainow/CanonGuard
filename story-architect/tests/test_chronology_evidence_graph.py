"""Tests for Story Architect V0.5.1."""

import sys
import unittest

from private_fixture_guard import require_reports
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from chronology_evidence_graph import build_graph, evidence_id


def fixture():
    path = "Season-1/S1E01.md"
    scenes = [
        {
            "scene_id": "s1", "episode_key": "S01E01",
            "source_path": path, "source_line": 10,
        },
        {
            "scene_id": "s2", "episode_key": "S01E01",
            "source_path": path, "source_line": 30,
        },
    ]

    nodes = [
        {
            "node_id": "n1", "episode_key": "S01E01",
            "source_path": path, "source_line": 1,
            "node_type": "DOCUMENT_TITLE", "parent_id": None,
        },
        {
            "node_id": "n2", "episode_key": "S01E01",
            "source_path": path, "source_line": 10,
            "node_type": "SLUGLINE", "parent_id": "n1",
        },
        {
            "node_id": "n3", "episode_key": "S01E01",
            "source_path": path, "source_line": 30,
            "node_type": "SLUGLINE", "parent_id": "n1",
        },
        {
            "node_id": "n4", "episode_key": "S01E01",
            "source_path": path, "source_line": 40,
            "node_type": "METADATA", "parent_id": "n1",
        },
    ]

    def ev(value, line, context_type="NARRATIVE_REFERENCE"):
        return {
            "type": "TIME", "value": value,
            "line": line, "column": 1,
            "context": value,
            "verified": False,
            "context_type": context_type,
        }

    chronology = {
        "episodes": [{
            "episode_key": "S01E01",
            "source_path": path,
            "evidence": [
                ev("01:00", 5),
                ev("08:00", 10, "SCENE_HEADING"),
                ev("02:10", 15),
                ev("09:00", 35),
                ev("10:00", 45),
            ],
        }],
    }

    canonical = {"scenes": scenes}
    structural = {"nodes": nodes}
    graph = {
        "scene_ids": ["s1", "s2"],
        "edges": [{
            "source_scene_id": "s1",
            "target_scene_id": "s2",
            "relation": "DOCUMENT_NEXT",
        }],
    }

    return chronology, canonical, structural, graph


class ChronologyEvidenceGraphTests(unittest.TestCase):

    def test_attribution_counts(self):
        result = build_graph(*fixture())
        summary = result["summary"]

        self.assertEqual(summary["evidence_total"], 5)
        self.assertEqual(summary["evidence_assigned"], 3)
        self.assertEqual(summary["evidence_unassigned"], 2)

    def test_heading_and_body_are_distinct(self):
        result = build_graph(*fixture())
        relations = [
            link["relation"]
            for link in result["scene_evidence_links"]
        ]
        self.assertEqual(
            relations.count("SCENE_HEADING_EVIDENCE"), 1
        )
        self.assertEqual(
            relations.count("SCENE_BODY_EVIDENCE"), 2
        )

    def test_no_story_chronology_inference(self):
        result = build_graph(*fixture())
        self.assertFalse(
            result["policy"]["automatic_story_before"]
        )
        self.assertFalse(
            result["policy"]["automatic_story_overlaps"]
        )
        self.assertTrue(all(
            not link["verified"]
            for link in result["scene_evidence_links"]
        ))

    def test_evidence_id_deterministic(self):
        chronology, *_ = fixture()
        evidence = chronology["episodes"][0]["evidence"][0]
        a = evidence_id("S01E01", "S01E01.md", evidence)
        b = evidence_id("S01E01", "S01E01.md", evidence)
        self.assertEqual(a, b)

    def test_graph_mismatch_rejected(self):
        inputs = list(fixture())
        inputs[3]["edges"] = []

        with self.assertRaises(ValueError):
            build_graph(*inputs)


    def test_unmatched_scene_heading_blocks_attribution(self):
        chronology, canonical, structural, graph = fixture()

        structural["nodes"].append({
            "node_id": "unmatched-heading",
            "episode_key": "S01E01",
            "source_path": "Season-1/S1E01.md",
            "source_line": 34,
            "node_type": "SCENE_HEADING",
            "parent_id": "n1",
        })

        result = build_graph(
            chronology, canonical, structural, graph
        )

        uncertain = [
            item for item in result["unassigned_evidence"]
            if item["reason"] == "SCENE_RANGE_UNCERTAIN"
        ]

        self.assertEqual(len(uncertain), 1)
        self.assertEqual(
            result["summary"]["evidence_assigned"], 2
        )



    def test_exact_heading_maps_to_next_canonical_scene(self):
        require_reports("chronology-evidence-graph-v051.json")

        from pathlib import Path
        import json

        base = (
            Path.home()
            / "StoryArchitect-Staging/Combat-Cinderella/reports"
        )

        report = json.loads(
            (base / "chronology-evidence-graph-v051.json")
            .read_text(encoding="utf-8")
        )

        evidence = {
            e["evidence_id"]: e
            for e in report["evidence"]
        }

        matched = [
            link for link in report["scene_evidence_links"]
            if link["attribution_basis"]
            == "CANONICAL_HEADING_EVIDENCE"
            and evidence[link["evidence_id"]]["episode_key"]
            == "S01E65"
            and evidence[link["evidence_id"]]["line"] == 1616
        ]

        self.assertEqual(len(matched), 1)
        self.assertEqual(
            matched[0]["scene_id"],
            "S01E65-SC013",
        )
        self.assertFalse(matched[0]["verified"])

    def test_exact_heading_integrity(self):
        require_reports(
            "chronology-evidence-graph-v051.json",
            "canonical-scene-v044.json",
        )

        from pathlib import Path
        import json

        base = (
            Path.home()
            / "StoryArchitect-Staging/Combat-Cinderella/reports"
        )

        report = json.loads(
            (base / "chronology-evidence-graph-v051.json")
            .read_text(encoding="utf-8")
        )
        canonical = json.loads(
            (base / "canonical-scene-v044.json")
            .read_text(encoding="utf-8")
        )

        records = {
            e["evidence_id"]: e
            for e in report["evidence"]
        }
        scenes = {
            s["scene_id"]: s
            for s in canonical["scenes"]
        }

        for link in report["scene_evidence_links"]:
            if link["attribution_basis"] != (
                "CANONICAL_HEADING_EVIDENCE"
            ):
                continue

            ev = records[link["evidence_id"]]
            scene = scenes[link["scene_id"]]

            self.assertEqual(
                ev["episode_key"], scene["episode_key"]
            )
            self.assertEqual(
                ev["source_path"], scene["source_path"]
            )
            self.assertTrue(any(
                h["source_line"] == ev["line"]
                and h["heading_raw"].strip()
                == ev["context"].strip()
                for h in scene["heading_evidence"]
            ))
            self.assertFalse(link["verified"])

if __name__ == "__main__":
    unittest.main()
