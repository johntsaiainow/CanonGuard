# CanonGuard v1.1.0 — Stable Release Notes

**Status:** Release candidate approved for documentation; merge and stable tag pending.

## Overview

CanonGuard v1.1 introduces evidence-first, read-only narrative analysis. Its four cooperating engines model event candidates, character participation, temporal relationships, and cross-episode links. A Story Intelligence CLI consolidates validation without editing manuscript sources.

## Release scope

1. **Event evidence:** Candidate events carry source-linked evidence; validation distinguishes verification from canon confirmation.
2. **Character participation:** Evidence-backed character-to-event participation candidates.
3. **Temporal relationships:** Explicit relations, with review flags for potential conflicts and cycles; no inferred canon chronology.
4. **Cross-episode linking:** Evidence-backed links across episode anchors; no automatic equivalence, identity, or merging.
5. **Story Intelligence CLI:** Read-only combined reports, with output safety checks to avoid writing into the incoming corpus and refusal to overwrite an existing report.

## Schema compatibility

- New writers emit stable `1.1.0` by default; legacy output is available only when explicitly selected by supported writer APIs.
- Readers support their corresponding `1.1.0-alpha1` through `1.1.0-alpha5` formats as applicable.
- Stable event registries accept supported legacy Alpha1 and stable nested event records; legacy Alpha1 registries enforce Alpha1 nested events.
- Unsupported or missing nested schema versions are rejected.

## Verified release-candidate evidence

At commit `ce8c832` on branch `develop/v1.1`:

| Check | Observed result |
| --- | --- |
| RC5 release gate | PASS |
| Unit tests | 323 passed |
| Four-engine CLI | VERIFIED |
| Real corpus sample | 236 files |
| Corpus SHA-256 before/after | Unchanged |
| Automatic canon confirmation | False |
| Automatic identity confirmation | False |
| Automatic merging | False |
| Strict preflight | PASS |

The real-corpus acceptance uses actual episode anchors and **synthetic** relationship data. It establishes integration and provenance behavior, not the factual correctness of real-story relationship graphs.

## Operational constraints

- Treat manuscript sources as read-only.
- Keep generated reports outside the incoming manuscript tree.
- Do not interpret verified evidence as canonical approval.
- Review conflicting temporal or cross-episode claims manually.

## Publication checklist

- [ ] Review these release documents and commit on `develop/v1.1`.
- [ ] Re-run RC5 gate at the new documentation commit.
- [ ] Confirm clean worktree and absence of existing `v1.1.0` tag.
- [ ] Fast-forward `main` only if its history remains an ancestor of `develop/v1.1`.
- [ ] Create annotated `v1.1.0` tag on the verified `main` commit.
- [ ] Publish/push only after explicit approval.
