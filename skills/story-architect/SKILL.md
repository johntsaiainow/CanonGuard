---
name: story-architect
description: Inventory and safely back up Markdown story Wikis. Use for Markdown inventory, duplicate detection, or a verified snapshot before story changes.
---

# Story Architect (v0.1)

Use the local CLI at `~/Projects/CanonGuard/story-architect/story-architect.py`.

## Supported commands

Inventory (read-only; output is a new file outside the Wiki):

```bash
python3 ~/Projects/CanonGuard/story-architect/story-architect.py inventory \
  --root ~/.llm-wiki/wiki \
  --output ~/Backups/StoryArchitect/inventory.json
```

Verified snapshot (creates a new archive and manifest):

```bash
python3 ~/Projects/CanonGuard/story-architect/story-architect.py backup \
  --root ~/.llm-wiki/wiki \
  --destination ~/Backups/StoryArchitect
```

## Rules

- Never modify, rename, delete, or rewrite canonical Wiki Markdown without explicit author approval.
- Always keep backup destination outside the source root.
- Do not overwrite an existing inventory; choose a new output filename.
- Treat duplicate hashes as candidates for review, not permission to delete files.
- This version backs up Markdown files only, not arbitrary attachments, Git history, or agent configuration.
- A verified backup is local; recommend an independent off-machine copy for disaster recovery.
- Do not claim episode extraction, continuity analysis, or restore commands exist in v0.1.
