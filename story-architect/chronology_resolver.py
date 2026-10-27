#!/usr/bin/env python3
"""Story Architect V0.4.0 — Read-only chronology evidence extractor."""

import argparse
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DATE_PATTERN = re.compile(
    r"(?<!\d)(20\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])(?!\d)"
)

TIME_PATTERN = re.compile(
    r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?!\d)"
)



SCENE_HEADING_PATTERN = re.compile(
    r"^(?:#{1,6}\s*)?(?:\*\*)?"
    r"(?:INT\./EXT\.|EXT\./INT\.|INT\.|EXT\.)",
    re.I,
)

SCHEDULE_PATTERN = re.compile(
    r"^>\s*.*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b",
    re.I,
)

STANDALONE_TIME_PATTERN = re.compile(
    r"^(?:\*\*)?\d{1,2}:\d{2}(?::\d{2})?(?:\*\*)?[。.!！]?\s*$"
)


def classify_evidence(line, evidence_type):
    """Classify context without claiming canon chronology."""

    stripped = line.strip()

    if SCENE_HEADING_PATTERN.search(stripped):
        return "SCENE_HEADING"

    if SCHEDULE_PATTERN.search(stripped):
        return "SCHEDULE_REFERENCE"

    if (
        evidence_type == "TIME"
        and STANDALONE_TIME_PATTERN.fullmatch(stripped)
    ):
        return "STANDALONE_TIMESTAMP"

    return "NARRATIVE_REFERENCE"

def extract_evidence(text):
    evidence = []

    for line_number, line in enumerate(text.splitlines(), 1):
        for kind, pattern in (
            ("DATE", DATE_PATTERN),
            ("TIME", TIME_PATTERN),
        ):
            for match in pattern.finditer(line):
                evidence.append({
                    "type": kind,
                    "value": match.group(0),
                    "line": line_number,
                    "column": match.start() + 1,
                    "context": line.strip()[:300],
                    "verified": False,
                    "context_type": classify_evidence(line, kind),
                })

    return evidence


def scan(root, inventory):
    results = []

    for episode in inventory["episodes"]:
        relative = episode["path"]
        path = root / relative

        if not path.is_file():
            raise FileNotFoundError(path)

        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        evidence = extract_evidence(content)

        results.append({
            "episode_key": episode["key"],
            "source_path": relative,
            "evidence_count": len(evidence),
            "evidence": evidence,
            "story_date": None,
            "story_date_status": "unverified",
        })

    counts = Counter(
        item["type"]
        for episode in results
        for item in episode["evidence"]
    )

    return {
        "schema_version": "0.4.1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_root": str(root.resolve()),
        "summary": {
            "episodes_scanned": len(results),
            "date_mentions": counts["DATE"],
            "time_mentions": counts["TIME"],
            "verified_story_dates": 0,
        },
        "episodes": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    inventory_path = args.inventory.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if not root.is_dir():
        parser.error(f"Source directory not found: {root}")

    if not inventory_path.is_file():
        parser.error(f"Inventory not found: {inventory_path}")

    if output == root or root in output.parents:
        parser.error("Output must be outside source directory")

    inventory = json.loads(
        inventory_path.read_text(encoding="utf-8")
    )

    report = scan(root, inventory)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(
        report["summary"],
        ensure_ascii=False,
        indent=2,
    ))
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
