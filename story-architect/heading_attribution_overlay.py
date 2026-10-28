#!/usr/bin/env python3
"""Story Architect V0.5.2 — read-only heading attribution overlay."""

import argparse
import json
import re
from pathlib import Path

SPECIAL = re.compile(
    r"^\s*#{1,6}\s*SCENE\s+\d+[A-Z]\b",
    re.IGNORECASE,
)


def build_overlay(canonical, structural, graph):
    scenes = {
        (
            scene["episode_key"],
            scene["source_path"],
            scene["source_line"],
        ): scene
        for scene in canonical["scenes"]
    }

    evidence = {
        item["evidence_id"]: item
        for item in graph["evidence"]
    }

    links_by_location = {}

    for link in graph["scene_evidence_links"]:
        item = evidence[link["evidence_id"]]
        key = (
            item["episode_key"],
            item["source_path"],
            item["line"],
        )
        links_by_location.setdefault(key, []).append(link)

    proposals = []
    unresolved = []

    for node in structural["nodes"]:
        heading = node.get("heading_raw", "")

        if not SPECIAL.search(heading):
            continue

        key = (
            node["episode_key"],
            node["source_path"],
            node["source_line"] + 1,
        )

        scene = scenes.get(key)

        if scene is None:
            unresolved.append({
                "episode_key": node["episode_key"],
                "source_path": node["source_path"],
                "source_line": node["source_line"],
                "heading_raw": heading,
                "reason": "NO_ADJACENT_CANONICAL_SCENE",
            })
            continue

        heading_evidence = scene.get("heading_evidence", [])

        if not any(
            h.get("source_line") == scene["source_line"]
            and h.get("kind") in {"INT", "EXT"}
            for h in heading_evidence
        ):
            unresolved.append({
                "episode_key": node["episode_key"],
                "source_path": node["source_path"],
                "source_line": node["source_line"],
                "heading_raw": heading,
                "reason": "ADJACENT_SCENE_NOT_VERIFIED_AS_SLUGLINE",
            })
            continue

        location = (
            node["episode_key"],
            node["source_path"],
            node["source_line"],
        )

        changes = []

        for link in links_by_location.get(location, []):
            if link["scene_id"] == scene["scene_id"]:
                continue

            if link["attribution_basis"] != "SOURCE_RANGE":
                continue

            changes.append({
                "evidence_id": link["evidence_id"],
                "original_scene_id": link["scene_id"],
                "proposed_scene_id": scene["scene_id"],
                "original_relation": link["relation"],
                "original_attribution_basis": link["attribution_basis"],
                "proposed_attribution_basis": "SPECIAL_HEADING_ADJACENCY",
            })

        proposals.append({
            "episode_key": node["episode_key"],
            "source_path": node["source_path"],
            "source_line": node["source_line"],
            "heading_raw": heading,
            "canonical_scene_id": scene["scene_id"],
            "canonical_source_line": scene["source_line"],
            "evidence_reassignments": changes,
            "verified": False,
            "review_required": True,
        })

    return {
        "schema_version": "0.5.2",
        "policy": {
            "read_only": True,
            "automatic_canon_mutation": False,
            "automatic_story_chronology": False,
            "overlay_applied": False,
        },
        "summary": {
            "special_headings": len(proposals) + len(unresolved),
            "adjacent_scene_proposals": len(proposals),
            "unresolved_headings": len(unresolved),
            "evidence_reassignment_proposals": sum(
                len(p["evidence_reassignments"])
                for p in proposals
            ),
        },
        "proposals": proposals,
        "unresolved": unresolved,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--canonical", required=True)
    parser.add_argument("--structural", required=True)
    parser.add_argument("--graph", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    def load(path):
        return json.loads(
            Path(path).read_text(encoding="utf-8")
        )

    result = build_overlay(
        load(args.canonical),
        load(args.structural),
        load(args.graph),
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== HEADING ATTRIBUTION OVERLAY V0.5.2 ===")
    print(json.dumps(result["summary"], indent=2))
    print("Report:", output)


if __name__ == "__main__":
    main()
