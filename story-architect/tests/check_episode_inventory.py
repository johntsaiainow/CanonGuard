import json
import re
from collections import Counter
from pathlib import Path

report = (
    Path.home()
    / "StoryArchitect-Staging/Combat-Cinderella"
    / "reports/episode-inventory.json"
)

data = json.loads(report.read_text(encoding="utf-8"))

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from episode_resolver import classify

root = (
    Path.home()
    / "StoryArchitect-Staging/Combat-Cinderella/incoming"
)

counts = Counter()
keys = {}
unclassified = []

for path in sorted(root.rglob("*.md")):
    relative = path.relative_to(root).as_posix()
    if not relative.startswith("Season-"):
        continue

    kind, key = classify(relative)
    counts[kind] += 1

    if key:
        keys.setdefault(key, []).append(relative)
    elif kind == "OTHER":
        unclassified.append(relative)

print("=== V0.3.1 CLASSIFICATION ===")
for kind, count in sorted(counts.items()):
    print(f"{kind}: {count}")

print("\n=== SEASON 1 EPISODES ===")
s1 = sorted(
    key for key in keys
    if re.fullmatch(r"S01E\d+", key)
)
print("Count:", len(s1))
print("First:", s1[:3])
print("Last:", s1[-3:])

expected = {f"S01E{i:02d}" for i in range(1, 76)}
print("Missing:", sorted(expected - set(s1)))
print("Unexpected:", sorted(set(s1) - expected))

print("\n=== DUPLICATE KEYS ===")
duplicates = {
    key: paths for key, paths in keys.items()
    if len(paths) > 1
}
for key, paths in duplicates.items():
    print(key, paths)
print("Total:", len(duplicates))

print("\n=== SPECIAL / EXTRA ===")
for key, paths in sorted(keys.items()):
    if "SP" in key or "EX+" in key:
        print(key, paths)

print("\n=== OTHER DOCUMENTS ===")
for path in unclassified:
    print(path)

assert len(s1) == 75, "Expected 75 Season 1 episodes"
assert not (expected - set(s1)), "Missing Season 1 episodes"
assert not duplicates, "Duplicate episode keys remain"
assert "S02SP01" in keys, "Missing S2SP01"
assert "S02EX+1" in keys, "Missing S2Ex+1"

print("\nV0.3.1 CLASSIFICATION CHECK: PASS")
