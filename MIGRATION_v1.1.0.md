# CanonGuard v1.1.0 — Migration Guide

## Who needs this guide?

Users moving from the v1.1 Alpha writers to the stable `1.1.0` schema. No automatic data migration is required solely to read supported legacy artifacts.

## Writer defaults

Newly created event registries, character participation graphs, temporal graphs, and cross-episode graphs now default to `schema_version: "1.1.0"`. New event candidates and Story Intelligence reports also use the stable version by default.

Legacy output is an explicit compatibility choice, not the default. Refer to each module's writer API before passing a legacy `schema_version` argument; do not assume every function has the same signature.

## Reader compatibility

| Artifact family | Legacy version | Stable version |
| --- | --- | --- |
| Event registry and candidates | `1.1.0-alpha1` | `1.1.0` |
| Character participation | `1.1.0-alpha2` | `1.1.0` |
| Temporal relationships | `1.1.0-alpha3` | `1.1.0` |
| Cross-episode links | `1.1.0-alpha4` | `1.1.0` |
| Story Intelligence reports | `1.1.0-alpha5` | `1.1.0` |

Reader support is module-specific. Do not assume an Alpha schema from one module is valid in another.

### Nested event schema rules

- Stable `1.1.0` registries accept supported nested events labeled `1.1.0-alpha1` or `1.1.0`.
- Legacy `1.1.0-alpha1` registries accept Alpha1 nested events, not stable nested events.
- Missing or unknown nested event versions are rejected.

## Safe upgrade procedure

1. Keep original Alpha JSON artifacts unchanged as a rollback reference.
2. Validate the existing artifact with the current read-only reader.
3. For newly generated artifacts, use stable writer defaults.
4. If conversion is necessary, build a new output artifact and validate it separately; do not silently relabel legacy JSON or overwrite source manuscripts.
5. Compare event IDs, evidence anchors, and validation results before accepting the new artifact.
6. Treat all verified evidence as **non-canonical** until explicitly reviewed and approved by a human.

## Release validation

From a clean `develop/v1.1` worktree, run:

```bash
python3 story-architect/rc5_release_gate.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --seasons 1,2
```

A passing gate confirms the tested integration and integrity constraints, not the completeness or truth of real narrative relationships.

## Rollback

Keep the `v1.0.0` tag intact. Do not rewrite or force-update release tags. Preserve legacy artifacts; do not perform in-place data migrations without an independently reviewed plan.
