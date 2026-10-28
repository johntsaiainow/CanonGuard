# CanonGuard v1.1 RC3 — Four-Engine Real-Anchor Integration

Runs all four Story Intelligence modules in **one CLI process** against two actual season episode source anchors. All event records, character identities, participation, temporal and cross-episode relations are **synthetic fixtures**, not observations or narrative claims.

- Event Evidence: one source anchor from each season.
- Participation: synthetic identity with `mentioned` candidate.
- Temporal: `UNKNOWN` candidate; no story order is asserted.
- Cross-Episode: synthetic `RELATED_EVENT` candidate; no identity or merge asserted.
- Sources are SHA-256 snapshotted before and after; symlinks are rejected.
- All registry inputs are written to a temporary directory outside the corpus.
- Does not edit manuscripts or write reports into the corpus.

Run:

```bash
python3 story-architect/rc3_four_engine_acceptance.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --seasons 1,2
```

**Scope limitation:** `full_four_engine_validation: true` means all four engines were exercised with real byte provenance and synthetic relations; `real_narrative_relationships_validated: false` means no actual plot relationship has been verified.
