#!/usr/bin/env python3
"""Story Architect V0.4.4 - numbered scene compatibility audit."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from scene_discovery import load_repair_manifest, read_source


NUMBERED_SCENE = re.compile(
    r"^\s*#{2,6}\s+"
    r"(?:\*\*)?"
    r"SCENE\s+(\d+)"
    r"\s*(?:[—–\-:：｜|]\s*(.*))?"
    r"(?:\*\*)?\s*$",
    re.IGNORECASE,
)


def find_numbered_scenes(text, episode_key, source_path):
    results = []

    for line_number, line in enumerate(text.splitlines(), 1):
        match = NUMBERED_SCENE.match(line)

        if not match:
            continue

        results.append({
            "episode_key": episode_key,
            "source_path": source_path,
            "source_line": line_number,
            "scene_number": int(match.group(1)),
            "heading_raw": line.strip(),
            "title_candidate": (match.group(2) or "").strip(),
            "discovery_method": "SCENE_NUMBERED",
            "verified": False,
        })

    return results


def build_report(root, inventory, existing, repairs=None):
    covered = {
        scene["episode_key"]
        for scene in existing["scenes"]
    }

    candidates = []
    scanned = 0

    for episode in inventory["episodes"]:
        if episode["key"] in covered:
            continue

        relative_path = episode["path"]
        source = root / relative_path

        if not source.is_file():
            raise FileNotFoundError(source)

        text = read_source(source, relative_path, repairs)

        candidates.extend(
            find_numbered_scenes(
                text,
                episode["key"],
                relative_path,
            )
        )

        scanned += 1

    counts = Counter(
        candidate["episode_key"]
        for candidate in candidates
    )

    return {
        "schema_version": "0.4.4-audit",
        "summary": {
            "uncovered_episodes_scanned": scanned,
            "numbered_scene_candidates": len(candidates),
            "episodes_with_candidates": len(counts),
            "episodes_still_uncovered": scanned - len(counts),
        },
        "episode_counts": dict(sorted(counts.items())),
        "candidates": candidates,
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
        load_repair_manifest(args.repair_manifest)
        if args.repair_manifest
        else None
    )

    report = build_report(
        root, inventory, existing, repairs
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report["summary"], indent=2))
    print("Report:", output)


if __name__ == "__main__":
    main()
