#!/usr/bin/env python3
"""Story Architect V0.5.1 — Chronology Evidence Attribution.

Evidence location is not verified story chronology.
Source manuscripts and previous reports remain read-only.
"""

import argparse
import hashlib
import json
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path


EXCLUDED_TYPES = {"METADATA", "OUTLINE", "VERSION"}


def evidence_id(episode_key, source_path, evidence):
    identity = [
        episode_key,
        source_path,
        evidence["type"],
        evidence["value"],
        evidence["line"],
        evidence["column"],
        evidence["context"],
        evidence["context_type"],
    ]
    raw = json.dumps(
        identity, ensure_ascii=False, separators=(",", ":")
    )
    return "evidence-" + hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:20]


def build_graph(chronology, canonical, structural, graph):
    scenes = canonical["scenes"]
    scene_ids = [s["scene_id"] for s in scenes]

    if len(scene_ids) != len(set(scene_ids)):
        raise ValueError("Duplicate canonical scene IDs")

    if (
        len(graph["scene_ids"]) != len(scene_ids)
        or set(graph["scene_ids"]) != set(scene_ids)
    ):
        raise ValueError("Scene graph IDs do not match canonical scenes")

    if any(
        edge["relation"] != "DOCUMENT_NEXT"
        for edge in graph["edges"]
    ):
        raise ValueError("Unexpected story chronology relation")

    scenes_by_episode = defaultdict(list)
    for scene in scenes:
        scenes_by_episode[scene["episode_key"]].append(scene)

    nodes_by_episode = defaultdict(list)
    for node in structural["nodes"]:
        nodes_by_episode[node["episode_key"]].append(node)

    for episode_scenes in scenes_by_episode.values():
        episode_scenes.sort(
            key=lambda s: (s["source_line"], s["scene_id"])
        )

    for episode_nodes in nodes_by_episode.values():
        episode_nodes.sort(key=lambda n: n["source_line"])

    # Verify the document-order graph against canonical scene order.
    expected_edges = set()
    for episode_scenes in scenes_by_episode.values():
        for a, b in zip(episode_scenes, episode_scenes[1:]):
            if a["source_line"] == b["source_line"]:
                continue
            expected_edges.add((a["scene_id"], b["scene_id"]))

    actual_edges = [
        (e["source_scene_id"], e["target_scene_id"])
        for e in graph["edges"]
    ]

    if (
        len(actual_edges) != len(set(actual_edges))
        or set(actual_edges) != expected_edges
    ):
        raise ValueError("Document-order graph mismatch")

    records = []
    links = []
    unassigned = []
    seen_ids = set()

    for episode in chronology["episodes"]:
        key = episode["episode_key"]
        source_path = episode["source_path"]

        episode_scenes = scenes_by_episode.get(key, [])
        episode_nodes = nodes_by_episode.get(key, [])

        if any(
            s["source_path"] != source_path
            for s in episode_scenes
        ):
            raise ValueError(f"Scene source mismatch: {key}")

        if any(
            n["source_path"] != source_path
            for n in episode_nodes
        ):
            raise ValueError(f"Structural source mismatch: {key}")

        scene_lines = [s["source_line"] for s in episode_scenes]
        node_lines = [n["source_line"] for n in episode_nodes]

        # Exact heading-to-canonical mapping from V0.4.4.
        heading_scene_by_line = {}

        for canonical_scene in episode_scenes:
            for heading in canonical_scene.get("heading_evidence", []):
                heading_line = heading["source_line"]

                if heading_line in heading_scene_by_line:
                    previous = heading_scene_by_line[heading_line]
                    if previous["scene_id"] != canonical_scene["scene_id"]:
                        raise ValueError(
                            f"Ambiguous canonical heading: {key}:{heading_line}"
                        )

                heading_scene_by_line[heading_line] = canonical_scene

        for evidence in episode["evidence"]:
            eid = evidence_id(key, source_path, evidence)

            if eid in seen_ids:
                raise ValueError(f"Duplicate evidence identity: {eid}")
            seen_ids.add(eid)

            record = {
                "evidence_id": eid,
                "episode_key": key,
                "source_path": source_path,
                **evidence,
            }
            records.append(record)

            line = evidence["line"]
            if not isinstance(line, int) or line < 1:
                raise ValueError(f"Invalid evidence line: {eid}")

            scene_pos = bisect_right(scene_lines, line) - 1
            node_pos = bisect_right(node_lines, line) - 1

            reason = None

            exact_heading_scene = heading_scene_by_line.get(line)

            if exact_heading_scene is not None:
                links.append({
                    "evidence_id": eid,
                    "scene_id": exact_heading_scene["scene_id"],
                    "relation": "SCENE_HEADING_EVIDENCE",
                    "verified": False,
                    "attribution_basis": "CANONICAL_HEADING_EVIDENCE",
                })
            elif scene_pos < 0:
                reason = "BEFORE_FIRST_SCENE"
            else:
                scene = episode_scenes[scene_pos]

                # Locate the active structural heading and its ancestors.
                active_node = (
                    episode_nodes[node_pos]
                    if node_pos >= 0 else None
                )
                node_by_id = {
                    n["node_id"]: n for n in episode_nodes
                }

                excluded = False
                cursor = active_node
                while cursor is not None:
                    if cursor["node_type"] in EXCLUDED_TYPES:
                        excluded = True
                        break
                    cursor = node_by_id.get(cursor["parent_id"])

                if excluded:
                    reason = "EXCLUDED_STRUCTURAL_SECTION"
                elif (
                    active_node is not None
                    and active_node["source_line"] > scene["source_line"]
                    and active_node["node_type"] in {
                        "ACT", "CHAPTER", "PROLOGUE",
                        "EPILOGUE", "SEGMENT",
                    }
                ):
                    reason = "BETWEEN_STRUCTURAL_SECTIONS"
                elif any(
                    node["node_type"] in {
                        "SCENE_HEADING",
                        "SLUGLINE",
                    }
                    and scene["source_line"] < node["source_line"] <= line
                    for node in episode_nodes
                ):
                    reason = "SCENE_RANGE_UNCERTAIN"
                else:
                    relation = (
                        "SCENE_HEADING_EVIDENCE"
                        if line == scene["source_line"]
                        else "SCENE_BODY_EVIDENCE"
                    )

                    links.append({
                        "evidence_id": eid,
                        "scene_id": scene["scene_id"],
                        "relation": relation,
                        "verified": False,
                        "attribution_basis": "SOURCE_RANGE",
                    })

            if reason is not None:
                unassigned.append({
                    "evidence_id": eid,
                    "episode_key": key,
                    "reason": reason,
                    "review_required": True,
                })

    if len(records) != len(links) + len(unassigned):
        raise ValueError("Evidence attribution accounting mismatch")

    attribution_counts = Counter(
        link["relation"] for link in links
    )
    reason_counts = Counter(
        item["reason"] for item in unassigned
    )

    return {
        "schema_version": "0.5.1",
        "policy": {
            "source_attribution_is_story_chronology": False,
            "automatic_story_before": False,
            "automatic_story_overlaps": False,
            "original_reports_unchanged": True,
        },
        "summary": {
            "canonical_scenes": len(scenes),
            "document_next_edges_preserved": len(graph["edges"]),
            "evidence_total": len(records),
            "evidence_assigned": len(links),
            "evidence_unassigned": len(unassigned),
            "attribution_counts": dict(sorted(attribution_counts.items())),
            "unassigned_reasons": dict(sorted(reason_counts.items())),
        },
        "evidence": records,
        "scene_evidence_links": links,
        "unassigned_evidence": unassigned,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chronology", type=Path, required=True)
    parser.add_argument("--canonical", type=Path, required=True)
    parser.add_argument("--structural", type=Path, required=True)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    def load(path):
        return json.loads(
            path.expanduser().read_text(encoding="utf-8")
        )

    report = build_graph(
        load(args.chronology),
        load(args.canonical),
        load(args.structural),
        load(args.graph),
    )

    output = args.output.expanduser().resolve()
    inputs = [
        args.chronology, args.canonical,
        args.structural, args.graph,
    ]
    if output in [p.expanduser().resolve() for p in inputs]:
        parser.error("Output must not overwrite an input report")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== STORY ARCHITECT V0.5.1 ===")
    print(json.dumps(
        report["summary"], ensure_ascii=False, indent=2
    ))
    print("Report:", output)


if __name__ == "__main__":
    main()
