# CanonGuard v1.0.0 — Release Notes

## Scope

First stable candidate of the read-only Story Architect unified CLI. This release packages the already tested RC1 and RC2 functionality; it does not add canon-editing behavior.

### Included capabilities

- Unified `story_architect.py query` for narrative text, character aliases, structural headings, scene annotations, and chronology evidence.
- Unified `story_architect.py continuity` for review cases, SHA-256 provenance and audit ledger/anchor verification.
- Chapter-form documents with no scene nodes are supported without manufacturing scenes.
- Source integrity handling for manuscripts with invalid UTF-8 bytes.
- RC2 end-to-end validation of representative cross-season queries and tested tamper scenarios.

### Acceptance evidence from baihu (user-run)

- 188 unit tests passed before release packaging.
- 9/9 RC2 E2E checks PASS; 0 FAIL; 0 SKIP.
- 232 source/index files checked unchanged during the RC2 run.
- Banshee case `CC-CONT-50D4FD440EFD` remained `UNDER_REVIEW`, with six S02E07 evidence records verified and no canon conflict automatically confirmed.

These are prior observed results, not a claim that the final release gate has already passed. Re-run the release gate after committing packaging files.

### Known limitations

- Character alias matching does not by itself verify identity.
- Heading intervals and nearest preceding scene annotations are structural hints, not verified narrative chronology.
- Dates mentioned in manuscript metadata may be unverified working references.
- E2E coverage is representative rather than an exhaustive canon audit.
- Ledger/anchor integrity is hash-based, not digitally signed.

### Upgrade

No database migration is required for this packaging-only release. Preserve the existing manuscript corpus and generated indexes. Commit all Phase 2, Phase 3, RC2, and packaging code before creating `v1.0.0`.
