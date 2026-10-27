#!/usr/bin/env python3
"""Story Architect V0.4.2 — Read-only scene timeline index."""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path


SCENE_PREFIX = re.compile(
    r"^(?:#{1,6}\s*)?(?:\*\*)?"
    r"(INT\./EXT\.|EXT\./INT\.|INT\.|EXT\.)",
    re.I,
)


def parse_heading(text):
    cleaned = text.strip()
    cleaned = re.sub(r"^#{1,6}\s*", "", cleaned)
    cleaned = cleaned.removeprefix("**")
    cleaned = cleaned.removesuffix("**").strip()

    match = SCENE_PREFIX.match(cleaned)
    if not match:
        return None

    scene_type = match.group(1).upper().rstrip(".")

    remainder = cleaned[match.end():].strip()

    # Preserve raw heading; location parsing remains provisional.
    location_raw = re.split(
        r"\s+-\s+",
        remainder,
        maxsplit=1,
    )[0].strip()

    return {
        "scene_type": scene_type,
        "location_raw": location_raw,
        "heading_raw": text.strip(),
    }


def build_scene_index(report):
    scenes = []

    for episode in report["episodes"]:
        grouped = defaultdict(list)

        for evidence in episode["evidence"]:
            if (
                evidence["type"] == "TIME"
                and evidence.get("context_type") == "SCENE_HEADING"
            ):
                grouped[evidence["line"]].append(evidence)

        for number, line in enumerate(sorted(grouped), 1):
            evidence = grouped[line]
            heading = parse_heading(evidence[0]["context"])

            if heading is None:
                continue

            scenes.append({
                "scene_id": f"{episode['episode_key']}-SC{number:03d}",
                "episode_key": episode["episode_key"],
                "source_path": episode["source_path"],
                "source_line": line,
                **heading,
                "time_candidates": [
                    item["value"] for item in evidence
                ],
                "story_date": None,
                "verified": False,
            })

    return {
        "schema_version": "0.4.2",
        "source_schema_version": report["schema_version"],
        "summary": {
            "scenes_indexed": len(scenes),
            "episodes_scanned": len(report["episodes"]),
            "scenes_with_multiple_times": sum(
                len(s["time_candidates"]) > 1
                for s in scenes
            ),
        },
        "scenes": scenes,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    source = args.input.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if source == output:
        parser.error("Input and output must be different")

    report = json.loads(source.read_text(encoding="utf-8"))

    if report.get("schema_version") != "0.4.1":
        parser.error("Expected chronology schema 0.4.1")

    index = build_scene_index(report)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(index["summary"], indent=2))
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
