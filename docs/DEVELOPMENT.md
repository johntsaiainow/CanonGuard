# Canon Guard Development

## Environment

- Linux
- Pi coding agent
- Python 3
- Local OpenAI-compatible LLM endpoint
- Markdown Wiki

## Working Directories

Development repository:

~/Projects/CanonGuard

Installed Pi extension:

~/.pi/agent/extensions/canon-guard.ts

Private Wiki:

~/.llm-wiki/wiki

Backups:

~/Backups/CanonGuard

## Baseline

Commit: f9e5586
Tag: baseline-v3.6

## Verified Results

- Citation verification: 7/7
- Semantic audit: 6/6
- Adversarial tests: 6/6
- Audit cache: MISS/HIT verified

## Development Rules

- Work in the development repository.
- Do not edit the installed extension directly.
- Keep test transcripts out of Git.
- Review source diffs before committing.
- Re-run verification after functional changes.
- Deploy only after explicit approval.

## Future Work

1. Cache invalidation and hardening
2. Evidence compression
3. Runtime enforcement
4. Story Architect CLI
5. Story Architect AI Skill
6. Markdown backup and restore manager
