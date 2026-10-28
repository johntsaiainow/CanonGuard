# CanonGuard v1.1 alpha1 — Event Evidence Registry

This is a **non-destructive, additive** first slice. It does not modify the existing unified CLI yet, and does not generate events automatically. Reviewers explicitly supply candidates and source anchors.

From `~/Projects/CanonGuard` on `develop/v1.1`, extract the archive to the repository root, then run:

```bash
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
python3 story-architect/event_registry.py --help
```

Example programmatic usage:

```python
import sys
sys.path.insert(0, 'story-architect')
from event_evidence import make_evidence, candidate, new_registry

incoming = '/path/to/private/incoming'
anchor = make_evidence(incoming, 'S01E01.md', 42)
event = candidate(incoming, event_id='evt-example-001',
                  summary='Reviewer-proposed event', evidence=anchor,
                  evidence_kind='mention', episode_key='S01E01')
registry = new_registry([event])
# Save registry JSON outside manuscript source directory, if desired.
```

To verify a saved registry:

```bash
python3 story-architect/event_registry.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --registry /path/to/event-registry.json --verify
```

Evidence kinds: `mention`, `assertion`, `depicted_event`, `inference`. These are **reviewer-assigned labels**, not machine-verified semantic judgments. `VERIFIED` means bytes match, not that the event is canon. The registry is an analysis artifact, not a manuscript or canon database.

Next slice: integrate a separate `events` subcommand into `story_architect.py` after testing with the full local repository; add source-derived candidates with explicit confidence limits and character participation links.
