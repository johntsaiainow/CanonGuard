"""Tests for Story Architect V0.5.0."""

import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]),
)

from scene_graph import build_graph


def fixture():
    scenes = [
        {
            "scene_id": "scene-b",
            "episode_key": "S01E01",
            "source_path": "S01E01.md",
            "source_line": 30,
        },
        {
            "scene_id": "scene-a",
            "episode_key": "S01E01",
            "source_path": "S01E01.md",
            "source_line": 10,
        },
        {
            "scene_id": "scene-c",
            "episode_key": "S01E02",
            "source_path": "S01E02.md",
            "source_line": 5,
        },
    ]

    nodes = [
        {
            "node_id": "node-" + s["scene_id"],
            "episode_key": s["episode_key"],
            "source_path": s["source_path"],
        }
        for s in scenes
    ]

    links = [
        {
            "scene_id": s["scene_id"],
            "node_id": "node-" + s["scene_id"],
        }
        for s in scenes
    ]

    return (
        {"scenes": scenes},
        {"nodes": nodes, "scene_links": links},
    )


class SceneGraphTests(unittest.TestCase):

    def test_document_order(self):
        canonical, structural = fixture()
        graph = build_graph(canonical, structural)

        self.assertEqual(len(graph["edges"]), 1)

        edge = graph["edges"][0]

        self.assertEqual(edge["source_scene_id"], "scene-a")
        self.assertEqual(edge["target_scene_id"], "scene-b")
        self.assertEqual(edge["relation"], "DOCUMENT_NEXT")

    def test_no_cross_episode_edges(self):
        canonical, structural = fixture()
        graph = build_graph(canonical, structural)

        for edge in graph["edges"]:
            self.assertNotEqual(
                edge["target_scene_id"],
                "scene-c",
            )

    def test_no_story_chronology_inference(self):
        canonical, structural = fixture()
        graph = build_graph(canonical, structural)

        self.assertFalse(
            graph["graph_policy"]["automatic_story_before"]
        )

        self.assertTrue(
            all(
                edge["relation"] == "DOCUMENT_NEXT"
                for edge in graph["edges"]
            )
        )

    def test_missing_structural_link_rejected(self):
        canonical, structural = fixture()
        structural["scene_links"].pop()

        with self.assertRaises(ValueError):
            build_graph(canonical, structural)

    def test_duplicate_scene_id_rejected(self):
        canonical, structural = fixture()
        canonical["scenes"].append(
            dict(canonical["scenes"][0])
        )

        with self.assertRaises(ValueError):
            build_graph(canonical, structural)

    def test_same_line_diagnostic(self):
        canonical, structural = fixture()
        canonical["scenes"][0]["source_line"] = 10

        graph = build_graph(canonical, structural)

        self.assertEqual(len(graph["edges"]), 0)
        self.assertEqual(len(graph["diagnostics"]), 1)
        self.assertEqual(
            graph["diagnostics"][0]["issue_code"],
            "SAME_LINE_SCENES",
        )


if __name__ == "__main__":
    unittest.main()
