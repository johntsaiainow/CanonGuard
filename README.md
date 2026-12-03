<p align="center">
  <img src="docs/branding/banner.svg" width="100%" alt="CanonGuard — Preserve the Source. Trace the Evidence. Let Humans Decide Canon." />
</p>

<p align="center">
  <strong>The Guardian of Canon</strong><br />
  Evidence-first manuscript intelligence, source provenance, and human-reviewed continuity.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Stable-v1.0.0-c49b60" alt="v1.0.0 stable" />
  <img src="https://img.shields.io/badge/v1.1.0-Release_Candidate-6b92a3" alt="v1.1.0 release candidate" />
  <img src="https://img.shields.io/badge/Python-3-4eacb7" alt="Python 3" />
  <img src="https://img.shields.io/badge/Runtime-Standard_Library-577c8d" alt="Python standard library" />
  <img src="https://img.shields.io/badge/Manuscripts-Read_Only-51a691" alt="Read-only manuscripts" />
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#what-v10-actually-does">Capabilities</a> ·
  <a href="#validation-and-release-gates">Validation</a> ·
  <a href="#security-and-privacy">Security</a> ·
  <a href="RELEASE_NOTES_v1.1.0.md">v1.1 Release Notes</a>
</p>

---

# CanonGuard / Story Architect

**Evidence-first, read-only manuscript intelligence and continuity review.**
**Stable release:** `v1.0.0` · **Runtime:** Python 3 (standard library) · **Interface:** JSON CLI

> **Release status:** The repository also includes [v1.1.0 release-candidate notes](RELEASE_NOTES_v1.1.0.md) and a [migration guide](MIGRATION_v1.1.0.md). These documents state that the v1.1.0 stable merge and tag remain pending; do not treat that candidate as a published stable release.

> **CanonGuard finds and explains evidence. It does not decide canon.**

CanonGuard is a local analysis toolkit for long-form, multi-episode fiction. It searches Markdown manuscripts, connects matching passages to structural and scene indexes, reports character-alias evidence, surfaces chronology references, and retrieves human-reviewed continuity cases with source-provenance and audit-integrity checks.

It was developed around the *Combat Cinderella* manuscript corpus, but its core ideas—source preservation, explicit uncertainty, and reproducible evidence—apply to other serialized writing projects.

## Contents

1. [Why this exists](#why-this-exists)
2. [What v1.0 actually does](#what-v10-actually-does)
3. [Mental model and architecture](#mental-model-and-architecture)
4. [Requirements and repository layout](#requirements-and-repository-layout)
5. [Quick start](#quick-start)
6. [Narrative query walkthrough](#narrative-query-walkthrough)
7. [Continuity review walkthrough](#continuity-review-walkthrough)
8. [How to interpret evidence](#how-to-interpret-evidence)
9. [Validation and release gates](#validation-and-release-gates)
10. [Security and privacy](#security-and-privacy)
11. [Scope and limitations](#scope-and-limitations)
12. [Roadmap](#roadmap)

## Why this exists

A long-running story is more than a collection of chapters. A single continuity question may involve:

- Different spellings and aliases for the same character.
- Prose chapters alongside scripts with explicit scene headings.
- Dates mentioned *inside* the story, dates used as background references, and dates describing the document itself.
- Early drafts, later revisions, and human decisions about which interpretation is canonical.
- Evidence spread across multiple seasons or episodes.

A conventional text search finds strings but does not explain their provenance or whether a match establishes a fact. A generative assistant may suggest an answer, but suggestions are not proof. CanonGuard bridges that gap by making **source passages and uncertainty visible**.

**Example:** A manuscript line mentions a prototype. That line is evidence of a *mention*; it does not, by itself, establish that the prototype was deployed in the story timeline. CanonGuard preserves this distinction rather than silently promoting the mention to canon.

## What v1.0 actually does

| Capability | What it provides | What it does **not** establish |
| --- | --- | --- |
| Narrative search | Matched manuscript lines with source locations | Whether every match is semantically relevant |
| Character registry | Literal alias matching and candidate character IDs | Verified identity from an alias alone |
| Structural index | Chapter, heading, and document-interval context | Exact scene chronology |
| Scene graph | Scene-node context where a corresponding node exists | A scene node for every prose chapter |
| Chronology evidence | Date/time references and verification flags | A confirmed event date from mere proximity |
| Continuity review | Candidate cases, evidence, review status | Automatic judgment that a canon conflict exists |
| Source provenance | Source-line verification against manuscript evidence | The truth of the narrative claim |
| Audit verification | Snapshot/ledger/anchor consistency checks | Cryptographic authenticity against every possible attacker |
| Unified CLI | Two stable query entry points: `query` and `continuity` | A fully merged semantic inference engine |

### Guiding rules

1. **Manuscripts are immutable inputs.** Analysis must not edit the source files.
2. **Evidence is not canon.** Human review is required for canon adjudication.
3. **Uncertainty is first-class data.** Unknown dates, identities, and relationships remain explicitly unverified.
4. **Every claim needs a trail.** Preserve source path, line number, and available integrity metadata.
5. **Document order is not story order.** Chapter sequence cannot prove fictional chronology.

## Mental model and architecture

```text
Local Markdown manuscripts (incoming/)  [read-only]
                 |
                 v
        Source / evidence extraction
                 |
        +--------+---------+-------------------+
        |                  |                   |
  Character registry  Structural index   Chronology evidence
        |                  |                   |
        +------------------+-------------------+
                           |
                  Scene graph / indexes
                           |
                  Narrative federation
                           |
               story_architect.py query
                           |
                  JSON evidence results

Continuity candidate snapshot ----+
Review ledger ---------------------+--> audit + provenance checks
Independent anchor ---------------+              |
                                                v
                              story_architect.py continuity
                                                |
                                      JSON reviewed cases
```

The indexes and review artifacts are **separate local JSON inputs**. A fresh clone of the code repository does not automatically contain the private manuscript corpus or generated reports.

### A useful distinction: four layers of confidence

- **Text match:** a phrase or alias occurs on a line.
- **Source provenance:** the evidence can be traced to the expected source bytes and location.
- **Interpretation:** the line might support a character, event, or chronology claim.
- **Canon decision:** an authorized human reviewer accepts that interpretation.

CanonGuard v1.0 concentrates on the first two layers and exposes review state for the others. It does not collapse all four into a single `true` flag.

## Requirements and repository layout

- Python 3, with standard-library modules for the v1.0 CLI.
- A checked-out CanonGuard repository.
- Local Markdown manuscripts for actual searches.
- Generated JSON indexes for enriched structural/scene/chronology results.
- `jq` is optional; examples use it to shorten JSON output.

Typical layout:

```text
CanonGuard/
└── story-architect/
    ├── story_architect.py           # Unified CLI
    ├── narrative_federation.py      # Manuscript search and annotations
    ├── narrative_schema_adapter.py  # Normalize index schemas
    ├── unified_story_query.py       # Continuity query
    ├── character_registry.json      # Curated alias registry
    ├── rc2_e2e.py                   # End-to-end validation
    ├── release_gate.py              # Stable release checks
    ├── RELEASE_CHECKLIST.md
    ├── RELEASE_NOTES_v1.0.0.md
    └── tests/
```

Local data **outside the Git repository** (example deployment):

```text
~/StoryArchitect-Staging/Combat-Cinderella/
├── incoming/          # Original manuscripts; never overwrite
└── reports/           # Generated indexes, review snapshots, test reports
```

These paths are deployment examples, not bundled sample data. Other modules may exist in the repository; the diagram shows the main v1.0 entry points.

## Quick start

From the repository root:

```bash
cd ~/Projects/CanonGuard

# Confirm the CLI and available flags.
python3 story-architect/story_architect.py --help
python3 story-architect/story_architect.py query --help
python3 story-architect/story_architect.py continuity --help

# Run the complete unit test suite.
python3 -m unittest discover \
  -s story-architect/tests -p 'test_*.py' -q
```

For the verified local `v1.0.0` release, the suite completed **193/193 tests**. This is an observed release result, not a guarantee that every future environment will reproduce it without the same source tree and inputs.

## Narrative query walkthrough

**Question:** Where does the manuscript mention Carrie in `S01E01`, and which chapter/scene/date evidence surrounds those mentions?

```bash
REPORTS="$HOME/StoryArchitect-Staging/Combat-Cinderella/reports"
INCOMING="$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming"

python3 story-architect/story_architect.py query \
  --incoming "$INCOMING" \
  --episode S01E01 \
  --character Carrie \
  --registry story-architect/character_registry.json \
  --structural-index "$REPORTS/structural-index-v045.json" \
  --scene-graph "$REPORTS/unified-scene-graph-v060.json" \
  --chronology "$REPORTS/chronology-evidence-v041.json" \
  --limit 150 \
  | jq '{interface_version, mode, matched_lines, returned_lines}'
```

Observed in the v1.0 acceptance corpus:

```json
{
  "interface_version": "1.0-rc1-phase3",
  "mode": "narrative",
  "matched_lines": 107,
  "returned_lines": 107
}
```

The interface version retains its RC1 Phase 3 identifier **inside the stable v1.0 release**; the Git release tag, rather than this JSON field, identifies the packaged stable version.

Three inspected matches were at source lines **16, 255, and 883**, respectively associated with a prologue, chapter five, and chapter twelve. These are observations from the acceptance corpus, not promises about arbitrary manuscripts.

### How to read one result

- `character.character_id`: candidate registry association, e.g. `CC-CHR-001`.
- `character.matched_aliases`: literal strings that matched the passage.
- `character.identity_verified: false`: **do not** interpret alias matching as confirmed identity.
- `structure.node_type`: chapter/prologue context from the structural index.
- `structure.relation: DOCUMENT_HEADING_INTERVAL_UNVERIFIED`: heading interval association, not proof of a chronological event.
- `scene.status: NO_SCENE_NODE`: a valid outcome for prose that lacks a canonical scene mapping.
- `chronology.document_date_references`: dates referenced somewhere in the document.
- `chronology.date_attribution_verified: false`: these references have **not** been confirmed as the event's date.

**Why `matched_lines` and `returned_lines` differ:** `--limit` caps returned results. It does not necessarily cap the number of lines that match during the scan. Increase the limit only when you need more returned records.

A simple phrase search is also available:

```bash
python3 story-architect/story_architect.py query \
  --incoming "$INCOMING" --episode S01E01 \
  --text 'ORSIRIS' --limit 20
```

This command searches for literal text; it does not perform generative semantic interpretation.

## Continuity review walkthrough

**Question:** What is the audited status of the Banshee continuity case in `S02E07`?

```bash
REPORTS="$HOME/StoryArchitect-Staging/Combat-Cinderella/reports"

python3 story-architect/story_architect.py continuity \
  --snapshot "$REPORTS/banshee-v095-snapshot.json" \
  --ledger "$REPORTS/continuity-review-v098.json" \
  --anchor "$REPORTS/continuity-review-v098.anchor.json" \
  --subject Banshee \
  --episode S02E07 \
  | jq '{matched_case_count, matched_evidence_count, audit,
         cases: [.cases[] | {case_id, case_review_status,
         canon_conflict_verified}]}'
```

Observed acceptance result:

| Field | Observed value | Meaning |
| --- | --- | --- |
| `matched_case_count` | `1` | One review case matched |
| `matched_evidence_count` | `6` | Six evidence records matched the episode |
| `audit.status` | `AUDIT_INTEGRITY_VERIFIED` | Audit inputs passed the integrity checks |
| `case_review_status` | `UNDER_REVIEW` | Human adjudication remains open |
| `canon_conflict_verified` | `false` | No verified canon-conflict decision |
| Evidence `provenance_status` | `VERIFIED` (all six) | The tested source references were verified |

The six `S02E07` source lines were **255, 277, 660, 757, 793, and 885**. They are evidence locations, not six independently confirmed canon violations.

### Why three audit files?

- **Snapshot:** saved candidate cases and evidence.
- **Ledger:** review history and integrity references, including the expected snapshot hash.
- **Anchor:** an independent checkpoint used to validate the ledger chain.

The CLI requires `--ledger` and `--anchor` **together** when audit verification is requested. In RC2, modified copies of each of the three inputs were rejected with exit code `2`.

**Important security nuance:** an audit chain detects inconsistent or modified inputs under the tested trust assumptions. If an attacker can replace the snapshot, ledger, anchor, and trusted reference material together, local hash checks alone are not a digital signature or remote attestation system.

## How to interpret evidence

| If you see… | Read it as… | Never read it as… |
| --- | --- | --- |
| `REGISTRY_LITERAL_ALIAS` | Text matched a curated alias | Identity proven |
| `identity_verified: false` | Identity is not adjudicated | A bug in the query |
| `NO_SCENE_NODE` | No corresponding scene mapping | The passage does not exist |
| `date_attribution_verified: false` | Date attribution remains open | The closest date is the story date |
| `provenance_status: VERIFIED` | Source evidence matches verification criteria | The claim itself is true |
| `UNDER_REVIEW` | Review is pending | Conflict established |
| `canon_conflict_verified: false` | No verified conflict recorded | Proof that the canon is consistent |

### A practical review workflow

1. Query a character or phrase in a specific episode.
2. Open the reported original manuscript and inspect the surrounding lines.
3. Use structural/scene context to locate the passage; do not treat the index as the primary source.
4. Compare other episodes and chronology evidence.
5. Open a continuity review case if the passages appear inconsistent.
6. Keep the case `UNDER_REVIEW` until an authorized reviewer makes an explicit decision.

CanonGuard helps with steps 1–4 and surfaces evidence and review state for steps 5–6. **It is not an automated canon judge.**

## Validation and release gates

The verified v1.0 release completed:

| Check | Result |
| --- | --- |
| Unit tests | **193/193 PASS** |
| RC2 end-to-end checks | **9 PASS, 0 FAIL, 0 SKIP** |
| Read-only source/index integrity | **232 monitored files unchanged** |
| Snapshot tampering test | Rejected |
| Ledger tampering test | Rejected |
| Anchor tampering test | Rejected |
| Release gate | `PASS` |
| Annotated Git tag | `v1.0.0` |

The tag points to commit `02d3880d5a867ff3a0330561514fe7813186eda0` in the verified local repository. This does **not** imply a remote GitHub release has already been published.

To rerun RC2 with the local corpus and reports:

```bash
REPORTS="$HOME/StoryArchitect-Staging/Combat-Cinderella/reports"
python3 story-architect/rc2_e2e.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" \
  --cli story-architect/story_architect.py \
  --registry story-architect/character_registry.json \
  --structural-index "$REPORTS/structural-index-v045.json" \
  --scene-graph "$REPORTS/unified-scene-graph-v060.json" \
  --chronology "$REPORTS/chronology-evidence-v041.json" \
  --snapshot "$REPORTS/banshee-v095-snapshot.json" \
  --ledger "$REPORTS/continuity-review-v098.json" \
  --anchor "$REPORTS/continuity-review-v098.anchor.json" \
  --output "$REPORTS/rc2-e2e-report.json"
```

The RC2 harness uses representative cross-season examples and integrity tests. It does **not** certify every sentence in the corpus.

After the report exists, the stable release gate can be run with:

```bash
python3 story-architect/release_gate.py \
  --repo "$PWD" \
  --report "$REPORTS/rc2-e2e-report.json" \
  --min-tests 193
```

The release gate checks the local repository and report; it **does not create Git tags** or publish to GitHub. See [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) and [RELEASE_NOTES_v1.0.0.md](RELEASE_NOTES_v1.0.0.md).

## Security and privacy

**The code repository and the story corpus should be separate.** The local `incoming/` manuscripts and `reports/` evidence files may contain unpublished writing or private review information.

Before pushing even to a **private** GitHub repository:

```bash
# Check the destination and the working tree.
git remote -v
git status --short

# Look for suspicious filenames in the full reachable Git history.
git log --all --name-only --format= | sort -u | \
  grep -Ei '(\.env|secret|credential|incoming|manuscript)' || true
```

This filename check is **not** a complete secret scan. Review tracked content and history, check for tokens and private manuscript text, and verify that the destination repository is private. A private GitHub repository is still a remote copy and should not contain credentials.

Do not automatically upload `incoming/`, `reports/`, private wiki material, or unreviewed continuity records. The separate private wiki at `~/.llm-wiki/wiki` is outside this project's workflow.

## Scope and limitations

- No automatic canon promotion, manuscript editing, or chronology inference from document order.
- Alias matching is literal, not entity resolution by an LLM.
- Structural and scene coverage depends on the generated indexes and source format.
- Malformed UTF-8 can be detected and safely handled by the validated pipeline; the original source bytes are not silently rewritten.
- SHA-256 checks verify byte consistency, not whether a story interpretation is correct.
- The CLI currently exposes **two** operations (`query` and `continuity`), not a unified event-inference API.
- Index-generation commands and workflows belong to the broader repository; this README focuses on the verified v1.0 query/review/release entry points.
- v1.0's release validation is strong for the tested workflows but is not exhaustive semantic certification of the entire corpus.

## Roadmap

**v1.0.0 — Stable:** evidence search, structural/scene annotations, chronology references, continuity review, provenance, audit verification, and release validation.

**v1.1 — Proposed, not yet implemented in the stable release:** event evidence registry, character participation links, candidate temporal relations, and cross-episode event linking. All inferred relationships must remain labeled as candidates until reviewed.

---

**Project principle:** *Preserve the source. Trace the evidence. Expose uncertainty. Let humans decide canon.*
