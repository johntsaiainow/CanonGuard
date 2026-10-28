"""Build review candidates from the Alpha 1 index.

Candidates are NOT gold labels.
Reads index JSON only; never reads manuscript bodies.
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from heading_classifier import classify_index


TARGETS = {
    "Season-0/S0E01": 8,
    "Season-0/S0E05": 8,
    "Season-1/S1E01": 8,
    "Season-1/S1E02": 8,
    "Season-1/S1E06": 8,
    "Season-2/S2SP01": 8,
    "Season-3/S3E01": 8,
}

CLASSES = (
    "SCENE_CANDIDATE",
    "STRUCTURAL_HEADING",
    "METADATA",
    "AMBIGUOUS",
)


def build_candidates(report):
    result = classify_index(report)
    groups = defaultdict(list)

    for item in result["headings"]:
        path = item["source_path"]

        for prefix in TARGETS:
            if path.startswith(prefix):
                groups[prefix].append(item)
                break

    candidates = []

    for prefix, limit in TARGETS.items():
        entries = groups[prefix]
        selected = []
        used = set()

        # Prefer coverage of different predicted classes.
        for category in CLASSES:
            for item in entries:
                key = (item["source_path"], item["start_line"])

                if (
                    item["heading_class"] == category
                    and key not in used
                ):
                    selected.append(item)
                    used.add(key)
                    break

        # Fill remaining slots deterministically.
        for item in entries:
            if len(selected) >= limit:
                break

            key = (item["source_path"], item["start_line"])

            if key not in used:
                selected.append(item)
                used.add(key)

        for item in selected[:limit]:
            candidates.append({
                "source_path": item["source_path"],
                "source_sha256": item["source_sha256"],
                "start_line": item["start_line"],
                "segment_sha256": item["segment_sha256"],
                "heading": item["heading"],
                "predicted_class": item["heading_class"],
                "classification_rule": item["classification_rule"],
                "review_required": item["review_required"],
                "expected_class": None,
                "annotation_status": "UNREVIEWED",
            })

    return {
        "schema_version": "1.2.0-alpha2",
        "kind": "golden_candidates",
        "label_policy": "HUMAN_REVIEW_REQUIRED",
        "allowed_classes": list(CLASSES),
        "candidates": candidates,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    with open(args.index, encoding="utf-8") as handle:
        report = json.load(handle)

    result = build_candidates(report)

    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    # Exclusive creation: never overwrite existing annotations.
    with output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print("=== ALPHA 2 GOLDEN CANDIDATES ===")
    print("Candidates:", len(result["candidates"]))
    print("Output:", output)
    print("Gold labels:", 0)
    print("Status: HUMAN REVIEW REQUIRED")


if __name__ == "__main__":
    main()
