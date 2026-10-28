#!/usr/bin/env python3
"""Story Architect V0.4.3 — Read-only complete scene discovery."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from scene_indexer import parse_heading


SCENE_PATTERN = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\*\*)?"
    r"(?:INT\./EXT\.|EXT\./INT\.|INT\.|EXT\.)",
    re.I,
)

TIME_PATTERN = re.compile(
    r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)"
)


def discover_scenes(text, episode_key, source_path):
    scenes = []

    for line_number, line in enumerate(text.splitlines(), 1):
        if not SCENE_PATTERN.match(line):
            continue

        heading = parse_heading(line)

        if heading is None:
            continue

        times = TIME_PATTERN.findall(line)

        scenes.append({
            "scene_id": (
                f"{episode_key}-SC{len(scenes) + 1:03d}"
            ),
            "episode_key": episode_key,
            "source_path": source_path,
            "source_line": line_number,
            **heading,
            "time_candidates": times,
            "has_explicit_time": bool(times),
            "story_date": None,
            "verified": False,
        })

    return scenes



def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_repair_manifest(path):
    report = json.loads(path.read_text(encoding="utf-8"))

    if report.get("schema_version") != "0.1":
        raise ValueError("Unsupported repair manifest schema")

    repairs = {}

    for entry in report["repairs"]:
        relative = entry["source_path"]

        if relative in repairs:
            raise ValueError(f"Duplicate repair entry: {relative}")

        repairs[relative] = entry

    return repairs


def read_source(source, relative_path, repairs=None):
    original = source.read_bytes()

    if not repairs or relative_path not in repairs:
        return original.decode("utf-8")

    entry = repairs[relative_path]

    if sha256(original) != entry["original_sha256"]:
        raise ValueError(f"Original source hash mismatch: {relative_path}")

    repaired_path = Path(entry["repair_path"])
    repaired = repaired_path.read_bytes()

    if sha256(repaired) != entry["repaired_sha256"]:
        raise ValueError(f"Repair hash mismatch: {relative_path}")

    return repaired.decode("utf-8")


def build_index(root, inventory, repairs=None):
    scenes = []
    missing_sources = []

    for episode in inventory["episodes"]:
        relative_path = episode["path"]
        source = root / relative_path

        if not source.is_file():
            missing_sources.append(relative_path)
            continue

        text = read_source(source, relative_path, repairs)

        scenes.extend(
            discover_scenes(
                text,
                episode["key"],
                relative_path,
            )
        )

    return {
        "schema_version": "0.4.3",
        "summary": {
            "episodes_scanned": len(inventory["episodes"]),
            "scenes_discovered": len(scenes),
            "scenes_with_explicit_time": sum(
                s["has_explicit_time"] for s in scenes
            ),
            "scenes_without_explicit_time": sum(
                not s["has_explicit_time"] for s in scenes
            ),
            "missing_sources": len(missing_sources),
        },
        "missing_sources": missing_sources,
        "scenes": scenes,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repair-manifest", type=Path)
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    inventory_path = args.inventory.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if not root.is_dir():
        parser.error("Source root does not exist")

    if output.is_relative_to(root):
        parser.error("Output must be outside source root")

    inventory = json.loads(
        inventory_path.read_text(encoding="utf-8")
    )

    repairs = (
        load_repair_manifest(args.repair_manifest.expanduser().resolve())
        if args.repair_manifest else None
    )

    index = build_index(root, inventory, repairs)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(index["summary"], indent=2))
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
