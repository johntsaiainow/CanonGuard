#!/usr/bin/env python3
"""Story Architect V0.4.5 — Structural Document Index.

Build Markdown heading hierarchies and link existing canonical scenes.
Document structure is not story chronology.
Source manuscripts are read-only.
"""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from scene_discovery import load_repair_manifest, read_source


HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")

ACT = re.compile(
    r"^(?:ACT\s+[IVXLC\d]+|第[一二三四五六七八九十百\d]+幕|終幕)",
    re.IGNORECASE,
)

CHAPTER = re.compile(
    r"^(?:CHAPTER\s+\d+|第[一二三四五六七八九十百\d]+章)",
    re.IGNORECASE,
)

NUMBERED_SCENE = re.compile(
    r"^SCENE\s+\d+\b", re.IGNORECASE
)

SLUGLINE = re.compile(
    r"^(?:INT\.|EXT\.|INT/EXT\.|EXT/INT\.|I/E\.)",
    re.IGNORECASE,
)

OUTLINE = re.compile(
    r"^(?:暫定樂章|故事大綱|劇情大綱|OUTLINE)",
    re.IGNORECASE,
)

METADATA = re.compile(
    r"^(?:正式閱讀順序|本集主題|本集核心|本集主題句|"
    r"篇章定位|連續性|設定備註|製作備註|作者備註)"
)

VERSION = re.compile(
    r"^(?:Version\s+[IVX\d]+(?:\s*:|\b)|版本[一二三四五\d]+)",
    re.IGNORECASE,
)


def normalize_title(title):
    """Remove simple Markdown emphasis surrounding heading text."""
    return title.strip().strip("*").strip()


def classify_heading(title, level, parent_type=None):
    """Classify document structure without promoting headings to scenes."""
    value = normalize_title(title)
    upper = value.upper()

    if level == 1:
        return "DOCUMENT_TITLE"

    if parent_type == "OUTLINE":
        return "OUTLINE"

    if OUTLINE.match(value):
        return "OUTLINE"

    if METADATA.match(value):
        return "METADATA"

    if upper.startswith("POST-CREDIT SCENE"):
        return "SPECIAL_SCENE_CANDIDATE"

    if NUMBERED_SCENE.match(value):
        return "SCENE_HEADING"

    if SLUGLINE.match(value):
        return "SLUGLINE"

    if ACT.match(value):
        return "ACT"

    if CHAPTER.match(value):
        return "CHAPTER"

    if upper.startswith("PROLOGUE") or value.startswith("前言"):
        return "PROLOGUE"

    if upper.startswith("EPILOGUE") or value.startswith("尾聲"):
        return "EPILOGUE"

    if (
        upper.startswith("COLD OPEN")
        or upper.startswith("TEASER")
        or upper.startswith("TAG")
    ):
        return "SEGMENT"

    if VERSION.match(value):
        return "VERSION"

    return "SECTION"


def make_node_id(episode_key, source_path, line, kind):
    """Deterministic identifier tied to source location."""
    raw = f"{episode_key}|{source_path}|{line}|{kind}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return f"struct-{digest}"


def scan_headings(text):
    """Yield headings outside fenced code blocks."""
    fence_char = None
    fence_length = 0

    for line_number, line in enumerate(text.splitlines(), 1):
        fence = FENCE.match(line)

        if fence:
            token = fence.group(1)
            char = token[0]

            if fence_char is None:
                fence_char = char
                fence_length = len(token)
            elif char == fence_char and len(token) >= fence_length:
                fence_char = None
                fence_length = 0

            continue

        if fence_char is not None:
            continue

        match = HEADING.match(line)
        if match:
            yield line_number, len(match.group(1)), line, match.group(2)


def build_index(root, inventory, canonical, repairs=None):
    nodes = []
    links = []
    diagnostics = []

    scenes_by_episode = defaultdict(list)

    for scene in canonical["scenes"]:
        scenes_by_episode[scene["episode_key"]].append(scene)

    episode_keys = set()
    linked_ids = set()

    for episode in inventory["episodes"]:
        key = episode["key"]
        relative = episode["path"]

        if key in episode_keys:
            raise ValueError(f"Duplicate episode key: {key}")

        episode_keys.add(key)

        source = root / relative
        if not source.is_file():
            raise FileNotFoundError(source)

        text = read_source(source, relative, repairs)

        root_id = make_node_id(key, relative, 0, "DOCUMENT")
        root_node = {
            "node_id": root_id,
            "episode_key": key,
            "source_path": relative,
            "source_line": 0,
            "heading_level": 0,
            "heading_raw": "",
            "node_type": "DOCUMENT",
            "parent_id": None,
            "verified": False,
        }

        nodes.append(root_node)
        episode_nodes = [root_node]
        stack = [root_node]

        for line, level, raw, title in scan_headings(text):
            while len(stack) > 1 and stack[-1]["heading_level"] >= level:
                stack.pop()

            parent = stack[-1]
            parent_type = parent["node_type"]

            # Outline context propagates to nested headings.
            if any(n["node_type"] == "OUTLINE" for n in stack):
                parent_type = "OUTLINE"

            kind = classify_heading(title, level, parent_type)

            node = {
                "node_id": make_node_id(key, relative, line, kind),
                "episode_key": key,
                "source_path": relative,
                "source_line": line,
                "heading_level": level,
                "heading_raw": raw,
                "node_type": kind,
                "parent_id": parent["node_id"],
                "verified": False,
            }

            nodes.append(node)
            episode_nodes.append(node)
            stack.append(node)

        if len(episode_nodes) == 1:
            diagnostics.append({
                "episode_key": key,
                "issue_code": "NO_MARKDOWN_HEADINGS",
                "severity": "INFO",
            })

        if len(episode_nodes) == 2:
            diagnostics.append({
                "episode_key": key,
                "issue_code": "DOCUMENT_TITLE_ONLY",
                "severity": "INFO",
            })

        for scene in scenes_by_episode[key]:
            scene_line = scene["source_line"]

            if scene["source_path"] != relative:
                raise ValueError(
                    f"Scene source mismatch: {scene['scene_id']}"
                )

            # The nearest preceding heading in document order.
            # This is structural containment, NOT chronological order.
            eligible = [
                n for n in episode_nodes
                if n["source_line"] <= scene_line
            ]

            nearest = max(
                eligible,
                key=lambda n: n["source_line"],
            )

            # When the scene itself is a heading, link directly.
            # Otherwise link to its nearest heading container.
            relation = (
                "HEADING_OF"
                if nearest["source_line"] == scene_line
                else "WITHIN_SECTION"
            )

            links.append({
                "scene_id": scene["scene_id"],
                "node_id": nearest["node_id"],
                "relation": relation,
                "verified": False,
            })

            linked_ids.add(scene["scene_id"])

    original_ids = [s["scene_id"] for s in canonical["scenes"]]

    if len(original_ids) != len(set(original_ids)):
        raise ValueError("Duplicate canonical scene IDs")

    if set(original_ids) != linked_ids:
        missing = set(original_ids) - linked_ids
        raise ValueError(f"Unlinked canonical scenes: {sorted(missing)}")

    node_ids = [n["node_id"] for n in nodes]

    if len(node_ids) != len(set(node_ids)):
        raise ValueError("Duplicate structural node IDs")

    counts = Counter(n["node_type"] for n in nodes)

    return {
        "schema_version": "0.4.5",
        "summary": {
            "episodes": len(episode_keys),
            "structural_nodes": len(nodes),
            "document_roots": counts["DOCUMENT"],
            "canonical_scenes_linked": len(links),
            "node_type_counts": dict(sorted(counts.items())),
            "diagnostics": len(diagnostics),
        },
        "nodes": nodes,
        "scene_links": links,
        "diagnostics": diagnostics,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--canonical", type=Path, required=True)
    parser.add_argument("--repair-manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    output = args.output.expanduser().resolve()

    if output.is_relative_to(root):
        parser.error("Output must be outside source root")

    inventory = json.loads(
        args.inventory.expanduser().read_text(encoding="utf-8")
    )
    canonical = json.loads(
        args.canonical.expanduser().read_text(encoding="utf-8")
    )

    repairs = (
        load_repair_manifest(args.repair_manifest.expanduser())
        if args.repair_manifest else None
    )

    report = build_index(root, inventory, canonical, repairs)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== STORY ARCHITECT V0.4.5 ===")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print("Report:", output)


if __name__ == "__main__":
    main()
