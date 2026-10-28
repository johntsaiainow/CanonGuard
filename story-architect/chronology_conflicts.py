#!/usr/bin/env python3
"""Story Architect V0.5.2 — evidence-based conflict candidates.

Read-only. Does not infer story chronology or modify canon.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path


def analyze(graph):
    evidence_by_id = {
        e["evidence_id"]: e
        for e in graph["evidence"]
    }

    by_scene = defaultdict(list)

    for link in graph["scene_evidence_links"]:
        ev = evidence_by_id[link["evidence_id"]]
        by_scene[link["scene_id"]].append(ev)

    candidates = []

    for scene_id, items in sorted(by_scene.items()):
        times = [
            e for e in items
            if e["type"] == "TIME"
        ]
        dates = [
            e for e in items
            if e["type"] == "DATE"
        ]

        heading_by_line = defaultdict(list)

        for ev in times:
            if ev.get("context_type") == "SCENE_HEADING":
                heading_by_line[ev["line"]].append(ev)

        for line, group in sorted(heading_by_line.items()):
            values = sorted(set(e["value"] for e in group))

            if len(values) > 1:
                candidates.append({
                    "code": "HEADING_MULTI_TIME",
                    "scene_id": scene_id,
                    "source_lines": [line],
                    "values": values,
                    "evidence_ids": sorted(
                        e["evidence_id"] for e in group
                    ),
                    "verified": False,
                    "review_required": True,
                })

        for code, group in (
            ("SCENE_TIME_REFERENCE_VARIATION", times),
            ("SCENE_DATE_REFERENCE_VARIATION", dates),
        ):
            values = sorted(set(e["value"] for e in group))

            if len(values) > 1:
                candidates.append({
                    "code": code,
                    "scene_id": scene_id,
                    "source_lines": sorted(
                        set(e["line"] for e in group)
                    ),
                    "values": values,
                    "evidence_ids": sorted(
                        e["evidence_id"] for e in group
                    ),
                    "verified": False,
                    "review_required": True,
                })

    return {
        "schema_version": "0.5.2",
        "policy": {
            "read_only": True,
            "automatic_story_chronology": False,
            "automatic_canon_mutation": False,
            "candidates_are_confirmed_conflicts": False,
        },
        "summary": {
            "evidence_total": len(graph["evidence"]),
            "assigned_evidence": len(graph["scene_evidence_links"]),
            "scenes_with_evidence": len(by_scene),
            "candidate_count": len(candidates),
        },
        "candidates": candidates,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    source = Path(args.input)
    destination = Path(args.output)

    graph = json.loads(source.read_text(encoding="utf-8"))
    result = analyze(graph)

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== STORY ARCHITECT V0.5.2 PHASE B ===")
    print(json.dumps(
        result["summary"],
        ensure_ascii=False,
        indent=2,
    ))
    print("Report:", destination)


if __name__ == "__main__":
    main()
