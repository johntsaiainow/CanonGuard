"""CanonGuard v1.2 Alpha 2: conservative heading classification.

Consumes Alpha 1 index JSON.
Never modifies manuscripts.
Does not confirm scenes, events, identities, or canon.
"""

import argparse
import json
import re
from collections import Counter

from document_classifier import classify_document


SCENE = re.compile(
    r"^SCENE(?:\s*\d+\b|\s*[—–:-])", re.I
)

SLUGLINE = re.compile(
    r"^(?:INT/EXT|EXT/INT|INT|EXT)\.\s+\S", re.I
)

SPECIAL = re.compile(
    r"^(?:COLD OPEN|EPILOGUE|POST-CREDITS|REWIND)\b", re.I
)

ACT = re.compile(
    r"^ACT\s+(?:[IVX]+|\d+)\b", re.I
)

PROLOGUE = re.compile(
    r"^PROLOGUE(?:\s*\([^\n]*\))?$", re.I
)

PREFACE = re.compile(
    r"^前言\s*[：:]\s*\S"
)

NEXT_CHAPTER = re.compile(
    r"^後續篇章$"
)

TEASER = re.compile(
    r"^TEASER(?:\s*[—–:-]\s*\S|$)", re.I
)

VERSION = re.compile(
    r"^\*{0,2}Version\s+(?:[IVX]+|\d+)\s*:\s*\S",
    re.I,
)

CHINESE_ACT = re.compile(
    r"^第[一二三四五六七八九十百零〇兩\d]+幕"
)

CHINESE_CHAPTER = re.compile(
    r"^第[一二三四五六七八九十百零〇兩\d]+章"
)

END = re.compile(
    r"^END OF EPISODE\b", re.I
)

EPISODE_TITLE = re.compile(
    r"^S-?\d+E\d+\s*[-—–:]", re.I
)

SERIES_TITLE = re.compile(
    r"^Combat Cinderella$", re.I
)

SEASON_EPISODE_LABEL = re.compile(
    r"^Season\s+\d+\s*,\s*Episode\s+\d+$", re.I
)

ORSIRIS_TITLE = re.compile(
    r"^ORSIRIS｜[^\n]+$"
)

SPECIAL_EPISODE_TITLE = re.compile(
    r"^S\d+SP\d+\s*[-—–:]\s*\S", re.I
)

METADATA = {
    "正式閱讀順序",
    "基本資料",
    "角色定位",
    "性格與特質",
    "能力與裝備",
    "人物關係",
    "劇情經歷",
    "正典依據與待定事項",
    "劇集核心",
    "人物焦點",
}


def classify_heading(heading, document_type):
    if not heading:
        return "AMBIGUOUS", "NO_HEADING", True

    value = heading.strip()

    if document_type not in {"EPISODE_SCRIPT", "SPECIAL_EPISODE"}:
        return "METADATA", "NON_SCRIPT_DOCUMENT", False

    if SCENE.match(value):
        return "SCENE_CANDIDATE", "SCENE_HEADING", False

    if SLUGLINE.match(value):
        return "SCENE_CANDIDATE", "SCREENPLAY_SLUGLINE", False

    if SPECIAL.match(value):
        return "STRUCTURAL_HEADING", "SPECIAL_SECTION", True

    if PROLOGUE.fullmatch(value):
        return "STRUCTURAL_HEADING", "PROLOGUE_CONTAINER", True

    if PREFACE.match(value):
        return "STRUCTURAL_HEADING", "PREFACE_HEADING", True

    if NEXT_CHAPTER.fullmatch(value):
        return "STRUCTURAL_HEADING", "NEXT_CHAPTER_PREVIEW", True

    if TEASER.match(value):
        return "STRUCTURAL_HEADING", "TEASER_SECTION", True

    if VERSION.match(value):
        return "STRUCTURAL_HEADING", "ALTERNATIVE_VERSION", True

    if ACT.match(value) or CHINESE_ACT.match(value):
        return "STRUCTURAL_HEADING", "ACT_HEADING", False

    if CHINESE_CHAPTER.match(value):
        return "STRUCTURAL_HEADING", "CHAPTER_HEADING", True

    if END.match(value):
        return "STRUCTURAL_HEADING", "END_MARKER", False

    if EPISODE_TITLE.match(value):
        return "METADATA", "EPISODE_TITLE", False

    if SERIES_TITLE.fullmatch(value):
        return "METADATA", "SERIES_TITLE", False

    if SEASON_EPISODE_LABEL.fullmatch(value):
        return "METADATA", "SEASON_EPISODE_LABEL", False

    if ORSIRIS_TITLE.fullmatch(value):
        return "METADATA", "BILINGUAL_TITLE", False

    if SPECIAL_EPISODE_TITLE.match(value):
        return "METADATA", "SPECIAL_EPISODE_TITLE", False

    if value == "本集收束重點":
        return "METADATA", "EPISODE_EDITORIAL_SUMMARY", False

    if value in METADATA:
        return "METADATA", "KNOWN_METADATA", False

    return "AMBIGUOUS", "UNKNOWN_SCRIPT_HEADING", True


def classify_index(report):
    headings = []

    for file in report["files"]:
        if file.get("status") != "INDEXED":
            continue

        document_type, _, _ = classify_document(
            file["source_path"]
        )

        for segment in file["segments"]:
            heading = segment.get("heading")
            if not heading:
                continue

            category, rule, review = classify_heading(
                heading, document_type
            )

            headings.append({
                "source_path": file["source_path"],
                "source_sha256": file["source_sha256"],
                "start_line": segment["start_line"],
                "segment_sha256": segment["segment_sha256"],
                "heading": heading,
                "document_type": document_type,
                "heading_class": category,
                "classification_rule": rule,
                "review_required": review,
            })

    return {
        "schema_version": "1.2.0-alpha2",
        "kind": "heading_classification",
        "headings": headings,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", required=True)
    args = parser.parse_args()

    with open(args.index, encoding="utf-8") as handle:
        report = json.load(handle)

    result = classify_index(report)
    counts = Counter(
        h["heading_class"] for h in result["headings"]
    )

    print("=== CANONGUARD HEADING CLASSIFICATION ===")

    for category, count in sorted(counts.items()):
        print(f"{category}: {count}")

    print("\n=== REVIEW REQUIRED ===")
    review = [
        h for h in result["headings"]
        if h["review_required"]
    ]

    print("Total:", len(review))

    for item in review[:40]:
        print(
            item["heading_class"],
            "|",
            item["source_path"],
            ":",
            item["start_line"],
            "|",
            item["heading"][:100],
        )


if __name__ == "__main__":
    main()
