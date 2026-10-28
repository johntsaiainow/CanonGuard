# CanonGuard v1.1 RC2-E2 — Episode-only Acceptance

This patch extends `story-architect/rc2_corpus_smoke.py` without changing its default behavior.

- `--episode-only` selects regular episode Markdown/text files directly beneath `Season-N/`.
- `--seasons 1,2` and `--limit-per-season 3` sample three episodes from each season.
- Paths remain relative to the full `incoming/` root.
- Planning, specials (`S2SP01`), and after-finale (`S2Ex+1`) are excluded.
- Full corpus SHA-256 snapshots run before and after the read-only test.
- Source anchors are mentions, **not** verified narrative event claims or canon promotions.
- This exercises the **event evidence engine only**, not all four engines.

Run:

```bash
python3 story-architect/rc2_corpus_smoke.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --episode-only --seasons 1,2 --limit-per-season 3
```

The expected sample_count is 6 and season_counts are {"1": 3, "2": 3} if enough valid files exist. Keep the patch uncommitted until the complete regression suite passes.
