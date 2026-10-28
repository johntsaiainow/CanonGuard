# CanonGuard v1.2.0-alpha1 starter (additive patch)

This patch adds `story-architect/scene_index.py` and isolated unit tests. It does **not** change existing v1.1 engines or schemas. It is a conservative **heading-based segment candidate index**, not a semantic scene recognizer. Every heading boundary is `AMBIGUOUS` until reviewed.

## Installation

From the repository root, first ensure `git status --short` is empty and create a development branch. Inspect the ZIP before extracting; then extract it at repository root. Run:

```bash
python3 -m unittest discover -s story-architect/tests -p 'test_scene_index.py' -v
python3 story-architect/scene_index.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --output "$HOME/CanonGuard-v1.2-alpha1-scene-index.json"
```

Output must not exist and must be outside the incoming corpus. This is not yet a release candidate. Existing RC5 gate is branch-specific and should not be used as a v1.2 release gate.
