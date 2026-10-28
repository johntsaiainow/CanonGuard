#!/usr/bin/env python3
"""Story Architect V0.5.0 — Evidence-safe Scene Relationship Graph."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def edge_id(source, target, relation):
    raw = f"{source}|{target}|{relation}"
    return "edge-" + hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:16]


def build_graph(canonical, structural):
    scenes = canonical["scenes"]
    structural_nodes = structural["nodes"]
    structural_links = structural["scene_links"]

    scene_ids = [scene["scene_id"] for scene in scenes]

    if len(scene_ids) != len(set(scene_ids)):
        raise ValueError("Duplicate canonical scene IDs")

    scene_by_id = {
        scene["scene_id"]: scene
        for scene in scenes
    }

    node_by_id = {
        node["node_id"]: node
        for node in structural_nodes
    }

    if len(node_by_id) != len(structural_nodes):
        raise ValueError("Duplicate structural node IDs")

    links_by_scene = defaultdict(list)

    for link in structural_links:
        scene_id = link["scene_id"]
        node_id = link["node_id"]

        if scene_id not in scene_by_id:
            raise ValueError(
                f"Unknown scene in structural link: {scene_id}"
            )

        if node_id not in node_by_id:
            raise ValueError(
                f"Unknown structural node: {node_id}"
            )

        scene = scene_by_id[scene_id]
        node = node_by_id[node_id]

        if (
            scene["episode_key"] != node["episode_key"]
            or scene["source_path"] != node["source_path"]
        ):
            raise ValueError(
                f"Cross-document structural link: {scene_id}"
            )

        links_by_scene[scene_id].append(link)

    for scene_id in scene_ids:
        if len(links_by_scene[scene_id]) != 1:
            raise ValueError(
                f"Expected exactly one structural link: {scene_id}"
            )

    episodes = defaultdict(list)

    for scene in scenes:
        episodes[scene["episode_key"]].append(scene)

    edges = []
    diagnostics = []

    for episode_key, episode_scenes in sorted(episodes.items()):
        ordered = sorted(
            episode_scenes,
            key=lambda s: (
                s["source_line"],
                s["scene_id"],
            ),
        )

        for previous, current in zip(ordered, ordered[1:]):
            if previous["source_path"] != current["source_path"]:
                raise ValueError(
                    f"Multiple source paths in episode: {episode_key}"
                )

            if previous["source_line"] == current["source_line"]:
                diagnostics.append({
                    "episode_key": episode_key,
                    "issue_code": "SAME_LINE_SCENES",
                    "scene_ids": [
                        previous["scene_id"],
                        current["scene_id"],
                    ],
                    "review_required": True,
                })
                continue

            edges.append({
                "edge_id": edge_id(
                    previous["scene_id"],
                    current["scene_id"],
                    "DOCUMENT_NEXT",
                ),
                "source_scene_id": previous["scene_id"],
                "target_scene_id": current["scene_id"],
                "relation": "DOCUMENT_NEXT",
                "evidence": {
                    "episode_key": episode_key,
                    "source_path": previous["source_path"],
                    "source_line": previous["source_line"],
                    "target_line": current["source_line"],
                    "basis": "SOURCE_LINE_ORDER",
                },
                "verified": True,
            })

    relation_counts = Counter(
        edge["relation"] for edge in edges
    )

    return {
        "schema_version": "0.5.0",
        "graph_policy": {
            "document_order_is_story_chronology": False,
            "cross_episode_inference": False,
            "automatic_story_before": False,
            "automatic_story_overlaps": False,
        },
        "summary": {
            "canonical_scenes": len(scenes),
            "episodes_with_scenes": len(episodes),
            "structural_links_validated": len(structural_links),
            "edges": len(edges),
            "relation_counts": dict(sorted(relation_counts.items())),
            "diagnostics": len(diagnostics),
        },
        "scene_ids": scene_ids,
        "edges": edges,
        "diagnostics": diagnostics,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--canonical", type=Path, required=True)
    parser.add_argument("--structural", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()

    canonical = json.loads(
        args.canonical.expanduser().read_text(encoding="utf-8")
    )
    structural = json.loads(
        args.structural.expanduser().read_text(encoding="utf-8")
    )

    graph = build_graph(canonical, structural)

    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(graph, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== STORY ARCHITECT V0.5.0 ===")
    print(json.dumps(
        graph["summary"],
        ensure_ascii=False,
        indent=2,
    ))
    print("Report:", output)


if __name__ == "__main__":
    main()
