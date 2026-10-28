# CanonGuard v1.1 RC5 — Final Release Hardening

Baseline: `d6a4b28` on `develop/v1.1`.

- Add negative-path and legacy/stable compatibility regression tests.
- Add read-only reproducible release gate: strict preflight, full unittest suite,
  four-engine real-corpus acceptance, before/after SHA-256 snapshot, strict preflight.
- Optional `--manifest` creates a new report exclusively **outside** the incoming corpus.
- No story content is printed; synthetic links are never treated as narrative facts.
- No engine, canon policy, or existing manuscript changes.

Install from repository root (clean worktree required before extraction):

```sh
unzip -n ~/Downloads/CanonGuard_v1.1_RC5_FinalHardening.zip -d .
python3 -m unittest discover -s story-architect/tests -p 'test_*.py' -q
```

Run release gate **after committing** the new files, because strict preflight
requires a clean worktree:

```sh
python3 story-architect/rc5_release_gate.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" --seasons 1,2
```

A PASS indicates evidence provenance and software integration, **not** real
narrative relationship truth. Do not merge or tag until the user approves.
