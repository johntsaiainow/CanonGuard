# CanonGuard v1.2.0-alpha2 — Release Candidate 1

**Status:** Alpha 2 Release Candidate 1 (RC1; not yet tagged or published)
**Development branch:** `develop/v1.2`
**Release type:** Additive, deterministic, read-only classification and regression improvements
**Canon mutation:** Not supported

## 1. Overview

CanonGuard Alpha 2 extends the Alpha 1 Markdown indexing foundation with conservative document-level and heading-level classification. It supports evidence organization and human review without asserting that a heading is a verified scene boundary or an approved canonical event.

Classification is not verification, and a classification result never authorizes manuscript changes or canon promotion.

## 2. Scope and Components

Alpha 2 includes:

- `story-architect/document_classifier.py`: deterministic document classification.
- `story-architect/heading_classifier.py`: conservative heading classification.
- Golden Dataset regression coverage for frozen, manually adjudicated labels.
- Public/private fixture-aware regression tests.
- Read-only evaluation of an existing Alpha 1 index.

Alpha 2 does **not** perform automatic manuscript rewriting, scene-boundary confirmation, chronology approval, canon promotion, or autonomous resolution of ambiguous headings.

## 3. Document Classification

The evaluated private corpus snapshot contained the following document types:

| Document type | Documents |
|---|---:|
| `EPISODE_SCRIPT` | 105 |
| `SPECIAL_EPISODE` | 2 |
| `EPISODE_OUTLINE` | 3 |
| `PLANNING_DOCUMENT` | 7 |
| `REFERENCE_DOCUMENT` | 108 |
| **Total** | **225** |

These are observed counts for one private corpus snapshot, not predictions for other repositories.

## 4. Heading Classification

The classifier returns one of four labels:

| Label | Interpretation |
|---|---|
| `SCENE_CANDIDATE` | A heading potentially associated with a narrative scene; **not** a confirmed scene boundary. |
| `STRUCTURAL_HEADING` | A heading organizing the document. |
| `METADATA` | A title, label, summary, or other non-scene metadata. |
| `AMBIGUOUS` | Insufficient rule-based evidence for a more specific classification. |

### Evaluated corpus

| Metric | Count |
|---|---:|
| Source documents | 225 |
| Successfully indexed documents | 222 |
| Documents with unsupported encoding | 3 |
| Markdown segments | 3,564 |
| Nonempty headings evaluated | 3,510 |

### Final heading distribution (Round 2E)

| Classification | Count |
|---|---:|
| `SCENE_CANDIDATE` | 1,145 |
| `STRUCTURAL_HEADING` | 601 |
| `METADATA` | 1,620 |
| `AMBIGUOUS` | 144 |
| **Total** | **3,510** |

The Round 2E changes relative to Round 2D affected eight headings, all moving from `AMBIGUOUS` to `METADATA`; no `SCENE_CANDIDATE` counts changed. The 144 remaining ambiguous headings are intentional review candidates, not automatically resolvable facts.

## 5. Frozen Golden Dataset

A private, manually adjudicated TSV contains **56 confirmed heading-classification labels**. It is intentionally kept outside the public repository.

| Evaluation | Correct / 56 | Agreement on frozen labels |
|---|---:|---:|
| Initial baseline | 44 | 78.57% |
| Round 2C | 48 | 85.71% |
| Round 2D | 51 | 91.07% |
| Round 2E | 56 | 100.00% |

**Important:** 56/56 is agreement with this specific frozen set, **not** a claim of 100% accuracy on unseen manuscripts. These labels do not confirm scene boundaries, chronology, or canon status.

Expected SHA-256 of the private Golden TSV:

```text
4a5817410e84ce4c417916c5f3b47b6791b0f1b563751d25a98bf8a2cb754f7c
```

The Golden regression verifies dataset integrity before evaluating its labels. Its source TSV is not shipped with the repository.

## 6. Running Tests

Run the complete test suite from the repository root:

```bash
PYTHONPATH=story-architect:story-architect/tests \
python3 -m unittest discover \
  -s story-architect/tests \
  -p 'test_*.py' -q
```

### Public mode: private fixtures unavailable

The Golden Dataset and some report-derived tests rely on private external files. When those files are missing, affected tests explicitly report `skipped`, rather than silently inventing replacement data.

To simulate an empty home directory for the fixture checks:

```bash
RC_HOME="$(mktemp -d)"
env -u CANONGUARD_GOLD_TSV \
  -u CANONGUARD_REQUIRE_PRIVATE_FIXTURES \
  HOME="$RC_HOME" \
  PYTHONPATH=story-architect:story-architect/tests \
  python3 -m unittest discover \
    -s story-architect/tests -p 'test_*.py' -q
RESULT=$?
rm -rf "$RC_HOME"
exit "$RESULT"
```

Observed RC1 local public-mode result:

```text
Ran 339 tests in 0.840s
OK (skipped=4)
Exit code: 0
```

The four skip events were: one Golden Dataset `setUpClass`, two chronology evidence test methods, and one heading-attribution `setUpClass`. Class-level skips are not equivalent to a count of skipped individual methods. This was a local isolated-HOME run, **not** independent public CI verification.

### Private strict mode: report fixtures required

The following report files are expected under `~/StoryArchitect-Staging/Combat-Cinderella/reports/` for the existing report-dependent regression tests:

- `canonical-scene-v044.json`
- `structural-index-v045.json`
- `chronology-evidence-graph-v051.json`

To run the private release gate:

```bash
CANONGUARD_REQUIRE_PRIVATE_FIXTURES=1 \
CANONGUARD_GOLD_TSV="$HOME/CanonGuard-alpha2-adjudication-batch7.tsv" \
PYTHONPATH=story-architect:story-architect/tests \
python3 -m unittest discover \
  -s story-architect/tests -p 'test_*.py' -q
```

Observed RC1 private-mode result:

```text
Ran 353 tests in 0.865s
OK
Exit code: 0
```

No skips were reported. The three private report fixtures were present, and the Golden TSV matched its expected SHA-256.

### Missing-fixture policy

`story-architect/tests/private_fixture_guard.py` checks for required private report files before report-dependent tests run:

- **Public mode:** absent reports cause an explicit `unittest.SkipTest`.
- **Strict mode:** `CANONGUARD_REQUIRE_PRIVATE_FIXTURES=1` makes absent reports fail the affected tests.
- **Present but malformed files:** parsing and assertions still fail normally; malformed data is not silently skipped.

The Golden Dataset has a separate availability and SHA-256 policy. `CANONGUARD_REQUIRE_PRIVATE_FIXTURES` controls report fixtures, **not** whether the Golden test must be present. For the full private release gate, explicitly supply `CANONGUARD_GOLD_TSV` and confirm that no skips occurred.

A negative test with an empty home directory and strict mode produced the expected two failures in the chronology module, confirming that missing private reports are not accepted in strict mode.

## 7. Privacy and Security Boundaries

Do not add private manuscripts, private report JSON, the Golden adjudication TSV, candidate exports, or local backup files to Git. The repository ignore rules help reduce accidental staging, but **`.gitignore` is not a substitute for auditing staged content or Git history**.

Before any release commit:

```bash
git status --short
git diff --check
git diff --cached --name-only
```

Inspect every staged file and ensure that no private source content is included. The private corpus and its generated reports remain outside the public release artifacts.

## 8. Safety and Interpretation

CanonGuard Alpha 2 is read-only with respect to manuscripts and canon records. It does not:

- Convert `SCENE_CANDIDATE` into a verified scene automatically.
- Treat Golden classification labels as scene-boundary adjudications.
- Resolve the 144 ambiguous headings without additional evidence.
- Modify canonical chronology, story text, or approved scene records.

Human review and independent evidence remain necessary for any later canon decision.

## 9. RC1 Acceptance Evidence

The following gates were observed in the local development environment:

| Gate | Observed result |
|---|---|
| Frozen Golden Dataset SHA-256 | Match |
| Round 2E Golden agreement | 56/56 |
| Public-mode full regression | 339 tests, 4 skip events, exit 0 |
| Strict missing-report negative test | Expected failures confirmed |
| Private-mode full regression | 353 tests, no skips, exit 0 |
| Python syntax check for fixture-guard patch | Pass |
| `git diff --check` | Pass |

These are **local candidate-validation results**, not an assertion that a public CI pipeline or a tagged release has been completed.

## 10. Known Limitations

- The rules are deterministic and conservative, not a general-purpose semantic guarantee.
- Results and counts are specific to the evaluated private snapshot.
- Some headings intentionally remain `AMBIGUOUS`.
- Public environments lack private regression fixtures and therefore skip certain tests.
- The existing fixture paths use `Path.home()`; a different deployment layout may require test configuration changes.
- Classification is not canon authority, scene verification, or chronology approval.

## 11. Release Checklist

Before creating or publishing an RC1 tag:

1. Review this document and all intended source changes.
2. Re-run public and private regression gates as appropriate.
3. Confirm the frozen Golden TSV checksum and zero skips in the private gate.
4. Inspect staged paths and diffs for private data.
5. Commit only the intended public files.
6. Verify the commit and tag explicitly; push only after approval.

**RC1 remains a candidate until the release commit and tag have been reviewed and created.**
