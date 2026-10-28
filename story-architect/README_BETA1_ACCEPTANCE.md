# CanonGuard v1.1 Beta 1 — Integration & Acceptance

This is an **acceptance-test-only** release. It does not modify any Alpha 1–5 production modules. It exercises the actual `story_intelligence.py` command via subprocess with a generated synthetic corpus, JSON inputs and optional report outputs.

## Coverage

- Four engines verified together in a single CLI execution.
- Event, character and episode query filters.
- Changed source bytes invalidate evidence and return exit code 2.
- Temporal ordering cycles are flagged as review requirements.
- Multiple competing cross-episode relation candidates are flagged for review.
- Verified source hashes never confirm event identity or promote canon.
- Input JSON and manuscript bytes remain unchanged.
- Reports can be created outside the corpus; existing reports cannot be overwritten.
- Reports inside the corpus and attempts at identity promotion are rejected.

The synthetic episode labels are test fixtures, **not** claims about Combat Cinderella canon. No private manuscripts are included.

## Run

```bash
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
python3 -m unittest discover -s story-architect/tests -p 'test_beta1_acceptance.py' -v
```

Expected full suite baseline: **263 tests** (252 existing + 11 new).

## Interpretation

`VERIFIED` means source anchors are intact, not that the claims are true or canonical. `REVIEW_REQUIRED` means a diagnostic is present, not that a story contradiction has been proven. `EVIDENCE_INVALID` means at least one evidence verification failed. Beta 1 validates the synthetic end-to-end path, **not** yet performance or quality on a full private manuscript corpus.

## Limitations

The CLI currently exits 2 for both review-required and evidence-invalid reports; inspect `summary.status` to distinguish them. Tests deliberately do not auto-merge events or mutate the canon. The CLI's report-path containment check is limited to its existing Alpha 5 behavior; this package does not claim a general filesystem sandbox.
