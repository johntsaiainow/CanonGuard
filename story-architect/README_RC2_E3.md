# RC2-E3 — Cross-Episode Acceptance

This test checks *cross-episode linkage mechanics*, not story facts. It samples one real Markdown episode from each of two seasons, constructs artificial event candidates and a synthetic `RELATED_EVENT` link, then validates the evidence, link guardrails, unified CLI, and byte-for-byte corpus integrity. The synthetic relation is **not** a claim that the two episodes actually share an event.

Run:

```bash
python3 story-architect/rc2_cross_episode_acceptance.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --seasons 1,2
```

No corpus writes, no automatic event merge, no canon promotion. Only the event evidence and cross-episode engines are invoked by this test (`cli_module_count: 2`). Full four-engine real-corpus validation requires reviewer-authored character/participation and temporal registries and remains pending.
