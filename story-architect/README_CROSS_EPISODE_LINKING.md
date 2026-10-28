# CanonGuard v1.1 Alpha 4 — Cross-Episode Event Linking

Reviewer-authored candidate links across distinct episode keys. No automatic
entity resolution, textual similarity scoring, manuscript changes, or canon promotion.

## Contents

- `story-architect/cross_episode_link.py` — pure link builder, validator and query.
- `story-architect/cross_episode_query.py` — read-only JSON CLI.
- `story-architect/tests/test_cross_episode_link.py` — 16 regression tests.

## Relations

- `SAME_EVENT_CANDIDATE` — possible identity, **not confirmed identity**.
- `RELATED_EVENT` — associated accounts/events, no identity assertion.
- `CONTRADICTORY_ACCOUNT` — reviewer flags a potentially conflicting account,
  **not** a factual contradiction verdict.

Each link has two independent byte-exact evidence anchors, each matching the
respective event's `evidence` list. Both events must have nonempty, distinct
`episode_key` values. All links stay `candidate`; `canon_confirmed`,
`identity_confirmed`, and `merge_performed` must remain `false`.

`validate_graph()` delegates to Alpha 1 `validate_registry()` and
`evidence_provenance.verify_evidence()`. An `all_verified` result proves
provenance only. Stale sources remain visible and produce a nonzero CLI exit.
Multiple distinct relations for the same pair produce a review diagnostic,
not a merge or automatic decision. No transitive identity inference.

## Install

From repository root:

```bash
unzip -n ~/Downloads/CanonGuard_v1.1_alpha4_CrossEpisodeLinking.zip -d .
mv README_ALPHA4.md story-architect/README_CROSS_EPISODE_LINKING.md
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
python3 story-architect/cross_episode_query.py --help
```

## CLI

```bash
python3 story-architect/cross_episode_query.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --events /path/to/reviewer_event_registry.json \
  --graph /path/to/reviewer_cross_episode_graph.json \
  --episode-key S01E01
```

This command does not generate a registry or extract events from manuscripts.
The two JSON inputs are supplied by a reviewer. Never place private manuscripts
in this repository or the patch ZIP.
