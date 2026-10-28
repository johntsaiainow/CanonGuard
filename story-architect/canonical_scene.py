#!/usr/bin/env python3
"""Story Architect V0.4.4 — Canonical Scene Index.

Conservative heading pairing, stable scene IDs, and reviewable candidates.
Source manuscripts are read-only.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from scene_compatibility import find_numbered_scenes
from scene_discovery import load_repair_manifest, read_source


def build_index(root, inventory, existing, repairs=None):
    old_by_episode = defaultdict(list)

    for scene in existing["scenes"]:
        old_by_episode[scene["episode_key"]].append(scene)

    numbered_by_episode = defaultdict(list)

    for episode in inventory["episodes"]:
        relative = episode["path"]
        source = root / relative

        if not source.is_file():
            raise FileNotFoundError(source)

        text = read_source(source, relative, repairs)

        numbered_by_episode[episode["key"]].extend(
            find_numbered_scenes(
                text, episode["key"], relative
            )
        )

    paired = {}
    candidates = []
    diagnostics = []

    for episode in inventory["episodes"]:
        key = episode["key"]
        old = old_by_episode[key]
        numbered = numbered_by_episode[key]

        used_old = set()

        for heading in numbered:
            possible = [
                scene for scene in old
                if scene["scene_id"] not in used_old
                and scene["source_path"] == heading["source_path"]
                and 1 <= (
                    scene["source_line"] - heading["source_line"]
                ) <= 2
            ]

            if len(possible) == 1:
                scene = possible[0]
                scene_id = scene["scene_id"]

                used_old.add(scene_id)
                paired[scene_id] = heading
            else:
                candidates.append({
                    **heading,
                    "node_type": "SCENE_CANDIDATE",
                    "canonical_status": "REVIEW_REQUIRED",
                    "verified": False,
                })

        # Scene numbers are document labels, not chronology.
        entries = sorted(
            numbered,
            key=lambda h: h["source_line"]
        )
        numbers = [h["scene_number"] for h in entries]

        if numbers:
            counts = Counter(numbers)
            duplicates = sorted(
                n for n, count in counts.items()
                if count > 1
            )
            gaps = sorted(
                set(range(min(numbers), max(numbers) + 1))
                - set(numbers)
            )
            decreases = [
                {
                    "previous_line": entries[i - 1]["source_line"],
                    "previous_number": numbers[i - 1],
                    "current_line": entries[i]["source_line"],
                    "current_number": numbers[i],
                }
                for i in range(1, len(entries))
                if numbers[i] < numbers[i - 1]
            ]

            if duplicates or gaps or decreases:
                diagnostics.append({
                    "episode_key": key,
                    "issue_code": "SCENE_NUMBER_SEQUENCE",
                    "severity": "WARNING",
                    "duplicate_numbers": duplicates,
                    "missing_numbers": gaps,
                    "decreases": decreases,
                    "review_status": "REVIEW_REQUIRED",
                })

    scenes = []

    for original in existing["scenes"]:
        scene = dict(original)

        evidence = [{
            "kind": original["scene_type"],
            "source_line": original["source_line"],
            "heading_raw": original["heading_raw"],
        }]

        match = paired.get(original["scene_id"])

        if match:
            evidence.insert(0, {
                "kind": "SCENE_NUMBERED",
                "source_line": match["source_line"],
                "heading_raw": match["heading_raw"],
                "scene_number": match["scene_number"],
            })

        scene["heading_evidence"] = evidence
        scene["canonical_status"] = (
            "AUTO_PAIRED" if match else "EXISTING_ONLY"
        )

        scenes.append(scene)

    original_ids = [s["scene_id"] for s in existing["scenes"]]
    output_ids = [s["scene_id"] for s in scenes]

    if output_ids != original_ids:
        raise ValueError("Existing scene IDs changed")

    if len(set(output_ids)) != len(output_ids):
        raise ValueError("Duplicate canonical scene IDs")

    summary = {
        "canonical_existing_scenes": len(scenes),
        "auto_paired_scenes": len(paired),
        "existing_only_scenes": len(scenes) - len(paired),
        "unmatched_numbered_candidates": len(candidates),
        "episodes_with_candidates": len({
            c["episode_key"] for c in candidates
        }),
        "numbered_headings": sum(
            len(v) for v in numbered_by_episode.values()
        ),
        "diagnostic_episodes": len(diagnostics),
    }

    return {
        "schema_version": "0.4.4",
        "summary": summary,
        "scenes": scenes,
        "candidate_nodes": candidates,
        "diagnostics": diagnostics,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--existing", type=Path, required=True)
    parser.add_argument("--repair-manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if output.is_relative_to(root):
        parser.error("Output must be outside source root")

    inventory = json.loads(
        args.inventory.read_text(encoding="utf-8")
    )
    existing = json.loads(
        args.existing.read_text(encoding="utf-8")
    )

    repairs = (
        load_repair_manifest(args.repair_manifest.expanduser())
        if args.repair_manifest else None
    )

    report = build_index(root, inventory, existing, repairs)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== STORY ARCHITECT V0.4.4 ===")
    print(json.dumps(report["summary"], indent=2))
    print("Report:", output)


if __name__ == "__main__":
    main()
