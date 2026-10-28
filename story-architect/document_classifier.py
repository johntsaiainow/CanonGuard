"""CanonGuard v1.2 Alpha 2: deterministic document classification.

Consumes Alpha 1 index JSON only.
Does not read or modify manuscript files.
Classification is not canon confirmation.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import PurePosixPath


STANDARD_EPISODE = re.compile(r"^S\d+E\d+\b", re.I)
PREQUEL_EPISODE = re.compile(r"^S-\d+E\d+\b", re.I)
SPECIAL_EPISODE = re.compile(
    r"^S\d+(?:SP\d+|Ex\+\d+)\b", re.I
)


def classify_document(source_path):
    path = PurePosixPath(source_path)
    parts = path.parts
    name = path.name

    if not parts:
        return "UNKNOWN", "UNKNOWN_PATH", True

    folder = parts[0]

    if folder.startswith("Season-"):
        if "Planning" in parts[1:-1]:
            return "PLANNING_DOCUMENT", "PLANNING_DIRECTORY", False

        if STANDARD_EPISODE.match(name):
            return "EPISODE_SCRIPT", "STANDARD_EPISODE_NAME", False

        if PREQUEL_EPISODE.match(name):
            return "EPISODE_SCRIPT", "PREQUEL_EPISODE_NAME", False

        if SPECIAL_EPISODE.match(name):
            return "SPECIAL_EPISODE", "SPECIAL_EPISODE_NAME", True

        if re.search(r"Outline|故事大綱|Mid-Arc", name, re.I):
            return "EPISODE_OUTLINE", "OUTLINE_FILENAME", False

        if re.search(r"時間線|閱讀順序|時間表|連續性", name):
            return "PLANNING_DOCUMENT", "PLANNING_FILENAME", False

        return "UNKNOWN", "UNRECOGNIZED_SEASON_DOCUMENT", True

    if folder in {
        "Characters",
        "Equipment",
        "Locations",
        "Lore",
        "References",
        "Ships",
    }:
        return "REFERENCE_DOCUMENT", "REFERENCE_DIRECTORY", False

    return "UNKNOWN", "UNKNOWN_DIRECTORY", True


def classify_index(report):
    documents = []

    for entry in report["files"]:
        kind, rule, review = classify_document(entry["source_path"])

        documents.append({
            "source_path": entry["source_path"],
            "source_sha256": entry["source_sha256"],
            "source_status": entry.get("status", "UNKNOWN"),
            "document_type": kind,
            "classification_rule": rule,
            "review_required": review,
        })

    return {
        "schema_version": "1.2.0-alpha2",
        "kind": "document_classification",
        "documents": documents,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", required=True)
    args = parser.parse_args()

    with open(args.index, encoding="utf-8") as handle:
        report = json.load(handle)

    result = classify_index(report)
    counts = Counter(
        item["document_type"] for item in result["documents"]
    )

    print("=== CANONGUARD DOCUMENT CLASSIFICATION ===")
    for kind, count in sorted(counts.items()):
        print(f"{kind}: {count}")

    print("\n=== REVIEW REQUIRED ===")
    for item in result["documents"]:
        if item["review_required"]:
            print(
                item["document_type"],
                "|",
                item["source_path"],
                "|",
                item["classification_rule"],
            )


if __name__ == "__main__":
    main()
