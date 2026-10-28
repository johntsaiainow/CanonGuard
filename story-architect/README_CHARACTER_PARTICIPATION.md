# CanonGuard v1.1 Alpha 2 — Character Participation Graph

Install in repository root with `unzip -n ... -d .`. No existing files are overwritten.

## Contract

- Reviewer-authored relationships only. No automated extraction, entity resolution, or canon promotion.
- Link evidence must be **identical to one of the referenced event's evidence anchors**.
- SHA-256 validation confirms byte provenance, not narrative semantics.
- Only `candidate` links are accepted in Alpha 2. `participant` is a proposed relationship label, **not** a verified fact.
- `characters` must be the list produced by existing `character_query.load_registry(path)`.
- Manuscripts remain read-only. The JSON registry and graph are supplied separately.

## Python API

```python
from character_participation import make_link, new_graph, validate_graph, query
link = make_link(link_id='link-1', event_id='evt-1', character_id='carrie',
                 relation='speaker', evidence=event['evidence'][0])
report = validate_graph(incoming, new_graph([link]), event_registry, characters)
filtered = query(report, character_id='carrie')
```

## CLI

```bash
python3 story-architect/participation_query.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --events /path/to/events.json \
  --characters /path/to/characters.json \
  --graph /path/to/participation.json \
  --character-id carrie
```

Paths to JSON inputs must refer to files you have explicitly created; this release does not generate registries automatically. CLI exits 2 for invalid data or changed evidence.

## Tests

```bash
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
```

Expected baseline after Alpha 1 hardening: 210 tests (200 existing + 10 new), assuming no other changes.
