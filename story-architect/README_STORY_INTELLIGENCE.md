# CanonGuard v1.1 Alpha 5 — Story Intelligence CLI

Unifies existing Alpha 1–4 **read-only, evidence-backed candidate** validators. No manuscript modification, no inferred canon promotion, no event merge, no automatic story-time inference.

## Files

- `story-architect/story_intelligence.py`
- `story-architect/tests/test_story_intelligence.py`

## Usage

```bash
python3 story-architect/story_intelligence.py \
  --incoming ~/StoryArchitect-Staging/Combat-Cinderella/incoming \
  --events /path/to/events.json \
  --characters /path/to/characters.json \
  --participation /path/to/participation.json \
  --temporal /path/to/temporal.json \
  --cross-episode /path/to/cross_episode.json \
  --report /path/outside/incoming/story_intelligence_report.json
```

Only `--incoming` and `--events` are required. Omitted optional modules are listed under `skipped`, not assumed empty or verified. `--participation` requires `--characters`. `--event-id`, `--character-id`, and `--episode-key` filter query results (not validation). Character filter requires participation, episode filter requires cross-episode.

Output schema: `1.1.0-alpha5`, with `summary`, `validations`, `queries`, `skipped`, and safety `policy`. `summary.status` is `VERIFIED`, `REVIEW_REQUIRED`, or `EVIDENCE_INVALID`. The latter two return exit code 2; valid results return 0. Structural or IO errors also return 2 with stderr diagnostic. No new evidence or canon is inferred.

By default prints JSON to stdout. `--report` creates a new JSON file exclusively and refuses overwrite; reports must be outside the resolved incoming corpus. No output file is created when validation raises an exception. If evidence is stale or review is required, a diagnostic report is still emitted, with exit code 2.

The CLI intentionally loads existing registry JSON. It does **not** create event/character registries or candidate links from manuscript text.

## Testing

```bash
python3 -m py_compile story-architect/story_intelligence.py story-architect/tests/test_story_intelligence.py
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
python3 story-architect/story_intelligence.py --help
```

Baseline from Alpha 4: 240 tests. Alpha 5 adds 12 tests; expected full-repo total **252**, subject to verification on baihu.
