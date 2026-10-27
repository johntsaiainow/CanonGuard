#!/usr/bin/env python3
"""Canon Guard V3.6 — cached semantic audit wrapper."""

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path.home() / ".pi/agent/tools"
AUDITOR = TOOLS / "canon-semantic-audit.py"
CACHE = Path.home() / ".cache/canon-guard/audits"
VERSION = "v3.6-cache-1"

def main():
    if len(sys.argv) != 2:
        print(
            "Usage: canon-audit-cache.py <pi-jsonl>",
            file=sys.stderr,
        )
        return 2

    source = Path(sys.argv[1]).expanduser().resolve()

    if not source.is_file():
        print(f"Missing input: {source}", file=sys.stderr)
        return 2

    if not AUDITOR.is_file():
        print(f"Missing auditor: {AUDITOR}", file=sys.stderr)
        return 2

    CACHE.mkdir(parents=True, exist_ok=True)

    # Include the auditor implementation itself so changes
    # to its prompt or model settings invalidate old results.
    payload = (
        VERSION.encode()
        + b"\0"
        + AUDITOR.read_bytes()
        + b"\0"
        + source.read_bytes()
    )

    key = hashlib.sha256(payload).hexdigest()
    cached = CACHE / f"{key}.json"

    started = time.monotonic()

    if cached.exists():
        try:
            data = json.loads(cached.read_text())
            print("=== CANON GUARD V3.6 ===")
            print("CACHE: HIT")
            print(f"RESULT: {data['overall']}")
            print(f"Cache: {cached}")
            print(
                f"Elapsed: "
                f"{time.monotonic()-started:.3f}s"
            )
            return 0 if data["overall"] == "PASS" else 1
        except (ValueError, KeyError):
            cached.unlink()

    print("=== CANON GUARD V3.6 ===", flush=True)
    print("CACHE: MISS", flush=True)

    # The V3.4 auditor writes its report next to
    # the input JSONL file.
    report = source.with_suffix(".audit.json")

    proc = subprocess.run(
        [sys.executable, str(AUDITOR), str(source)],
        check=False,
    )

    if proc.returncode not in (0, 1):
        print(
            f"Auditor error: exit {proc.returncode}",
            file=sys.stderr,
        )
        return proc.returncode

    if not report.is_file():
        print("Auditor report missing", file=sys.stderr)
        return 2

    data = json.loads(report.read_text())
    overall = data.get("overall")

    if overall not in ("PASS", "FAIL", "REVIEW"):
        print("Invalid audit report", file=sys.stderr)
        return 2

    # Cache only completed, valid audit reports.
    tmp = cached.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2)
    )
    os.replace(tmp, cached)

    print(f"CACHE: STORED")
    print(f"RESULT: {overall}")
    print(
        f"Elapsed: {time.monotonic()-started:.3f}s"
    )

    return 0 if overall == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())
