# CanonGuard v1.1 RC4-B — Stable Writers and Schema Consistency

Baseline: `develop/v1.1` commit `4ebdb59` (RC4-A). Installer validates source hashes, branch, commit and worktree before any write. The installer is one-shot; do not rerun after successful installation.

- Default candidate, registry and graph writers: `1.1.0`.
- Explicit legacy writer opt-in: `schema_version='1.1.0-alpha1'` for candidates/registries, corresponding legacy `SCHEMA` for graphs.
- Legacy registry accepts only Alpha1 events; stable registry accepts Alpha1 or stable events. Missing/unknown event schemas are rejected.
- Validation reports and unified Story Intelligence report: `1.1.0`. Existing reports are not rewritten.
- All canon/identity/merge safety rules remain in place.

**Compatibility note:** Old tests asserting Alpha as the *default* writer or report version will require updated assertions. This patch intentionally changes defaults; do not weaken production schema checks to satisfy old expectations. Run all tests and review failures before committing. Do not alter manuscripts.
