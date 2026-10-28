# CanonGuard v1.1 Alpha 3 — Temporal Relationship Engine

Reviewer-authored, evidence-backed candidate relations between two event IDs.

## Included

- `story-architect/temporal_relationship.py`: `make_link`, `new_graph`, `validate_graph`, `query`.
- `story-architect/temporal_query.py`: read-only JSON CLI.
- `story-architect/tests/test_temporal_relationship.py`: 14 regression tests.

## Semantics

- `BEFORE`: left event before right event.
- `AFTER`: left event after right event.
- `OVERLAPS`: asserted interval overlap; **not** equality or ordering.
- `UNKNOWN`: no assertion of temporal order; does not negate other candidate links.
- All links remain `candidate`, `canon_confirmed: false`.
- Evidence must be an exact anchor from at least one of the two referenced events.
- Provenance checks exact source bytes using existing `verify_evidence`.
- `ORDER_CYCLE`: explicit strict-order candidate links form a directed cycle.
- `ORDER_OVERLAP_CONFLICT`: explicit strict-order and overlap claims exist for the same pair. This is a **review diagnostic**, not proof of contradiction: interval semantics may allow overlap and start-time precedence. Treat it as a potentially ambiguous claim pending human review.
- Stale links do not contribute to conflict diagnostics; their provenance status is still reported.
- No chronological ordering is inferred from episode number, file position, scene order or narrative sequence.
- No transitive relations are emitted; no canon mutation; manuscripts are read-only.

## CLI

```bash
python3 story-architect/temporal_query.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --events /path/to/event_registry.json \
  --graph /path/to/temporal_graph.json \
  --event-id evt-1
```

CLI exit status: 0 for fully verified, no diagnostics; 2 for invalid input, stale evidence or review diagnostics. JSON report is emitted for valid inputs, including diagnostics.

## Install and test

```bash
unzip -n CanonGuard_v1.1_alpha3_TemporalRelationships.zip -d .
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
```

Expected on the 210-test Alpha 2 baseline: **224 tests**. Review and commit only after full suite passes.
