#!/usr/bin/env python3
"""Canon Guard V3.3 — Offline citation verifier."""

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path.home() / ".llm-wiki/wiki"

SOURCE_RE = re.compile(r"^SOURCE:\s*(.+?)\s*$")
EVIDENCE_LINE_RE = re.compile(r"^(\d+): (.*)$")

# Recognizes citations such as:
# `entities/hestia.md` 第 31 行
# `entities/hestia.md` (Line 27-29)
# `entities/hestia.md` 第 27–29 行
CITATION_RE = re.compile(
    r"`([^`\n]+\.md)`\s*"
    r"(?:"
    r"第\s*(\d+)(?:\s*[-–~]\s*(\d+))?\s*行"
    r"|"
    r"\(\s*(?:Line|Lines)\s*(\d+)"
    r"(?:\s*[-–~]\s*(\d+))?\s*\)"
    r")",
    re.IGNORECASE,
)


def load_jsonl(path):
    records = []
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSONL at line {number}: {exc}"
                ) from exc
    return records


def message_text(message):
    parts = []
    for part in message.get("content") or []:
        if part.get("type") == "text":
            parts.append(part.get("text", ""))
    return "\n".join(parts)


def collect(records):
    evidence_messages = []
    assistant_messages = []

    for record in records:
        if record.get("type") != "message_end":
            continue

        msg = record.get("message") or {}

        if msg.get("customType") == "canon-guard":
            evidence_messages.append(message_text(msg))

        if msg.get("role") == "assistant":
            content = message_text(msg)
            if content.strip():
                assistant_messages.append(content)

    return evidence_messages, assistant_messages


def parse_evidence(texts):
    sources = defaultdict(dict)
    current = None

    for text in texts:
        for line in text.splitlines():
            match = SOURCE_RE.match(line)
            if match:
                current = match.group(1).strip()
                sources[current]
                continue

            match = EVIDENCE_LINE_RE.match(line)
            if current and match:
                number = int(match.group(1))
                sources[current][number] = match.group(2)

    return sources


def safe_wiki_path(source):
    path = (ROOT / source).resolve()
    root = ROOT.resolve()

    if not path.is_relative_to(root):
        return None

    return path


def verify(records):
    evidence_messages, answers = collect(records)
    evidence = parse_evidence(evidence_messages)

    if not evidence_messages:
        print("ERROR: No canon-guard evidence found.")
        return 2

    if not answers:
        print("ERROR: No assistant text answer found.")
        return 2

    answer = answers[-1]
    citations = list(CITATION_RE.finditer(answer))

    print("=== CANON GUARD V3.3 ===")
    print(f"Evidence messages: {len(evidence_messages)}")
    print(f"Evidence sources:  {len(evidence)}")
    print(f"Citations found:   {len(citations)}")
    print()

    if not citations:
        print("FAIL: No recognizable citations found.")
        return 1

    failures = 0
    checked = 0

    for match in citations:
        source = match.group(1)
        first = int(match.group(2) or match.group(4))
        last = int(match.group(3) or match.group(5) or first)

        problems = []

        if last < first or last - first > 100:
            problems.append("invalid citation range")

        lines = evidence.get(source)

        if lines is None:
            problems.append("source absent from evidence")
        elif not problems:
            missing = [
                number
                for number in range(first, last + 1)
                if number not in lines
            ]
            if missing:
                problems.append(
                    "lines absent from evidence: "
                    + ", ".join(map(str, missing[:10]))
                )

        path = safe_wiki_path(source)

        if path is None:
            problems.append("unsafe source path")
        elif not path.is_file():
            problems.append("source missing on disk")
        elif lines is not None:
            disk_lines = path.read_text(
                encoding="utf-8"
            ).splitlines()

            for number in range(first, last + 1):
                if number not in lines:
                    continue

                if number > len(disk_lines):
                    problems.append(
                        f"disk line {number} does not exist"
                    )
                elif lines[number] != disk_lines[number - 1]:
                    problems.append(
                        f"disk/evidence mismatch at line {number}"
                    )

        checked += 1

        if problems:
            failures += 1
            status = "FAIL"
        else:
            status = "PASS"

        print(f"[{status}] {source} : {first}-{last}")

        for problem in problems:
            print(f"       {problem}")

    print()
    print("=== SUMMARY ===")
    print(f"Checked: {checked}")
    print(f"Passed:  {checked - failures}")
    print(f"Failed:  {failures}")

    if failures:
        print("RESULT: FAIL — citation integrity issues")
        return 1

    print("RESULT: PASS — structural citation integrity")
    print("NOTE: Semantic claim support was not evaluated.")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "jsonl",
        type=Path,
        help="Pi JSONL test output",
    )
    args = parser.parse_args()

    if not args.jsonl.is_file():
        print(f"ERROR: File not found: {args.jsonl}")
        return 2

    try:
        return verify(load_jsonl(args.jsonl))
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
