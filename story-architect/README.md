# CanonGuard / Story Architect v1.0.0

**Evidence-first, read-only story analysis for the Combat Cinderella manuscript corpus.**

CanonGuard locates manuscript passages, annotates character-alias and structural evidence, and queries human-reviewed continuity cases. It **does not** rewrite manuscripts, infer a verified story date from document order, automatically approve a character identity, or promote an unverified continuity candidate into canon.

## Requirements

- Python 3 with standard library (the CLI itself uses no third-party Python packages).
- The CanonGuard repository with `story-architect/` modules and tests.
- Local manuscript directory and, for enriched queries, generated JSON indexes.
- `jq` is optional and only used for formatting examples.

Run from the repository root:

```bash
cd ~/Projects/CanonGuard
python3 -m unittest discover -s story-architect/tests -p 'test_*.py' -q
python3 story-architect/story_architect.py --help
```

## Corpus and reports

Default corpus: `~/StoryArchitect-Staging/Combat-Cinderella/incoming/`.

Typical reports directory: `~/StoryArchitect-Staging/Combat-Cinderella/reports/`.

These are **local paths**, not bundled with the release. Preserve original manuscripts and the existing source indexes. Never point generated report output into the manuscript tree.

## Narrative query

```bash
REPORTS="$HOME/StoryArchitect-Staging/Combat-Cinderella/reports"
python3 story-architect/story_architect.py query \
  --episode S01E01 --character Carrie \
  --registry story-architect/character_registry.json \
  --structural-index "$REPORTS/structural-index-v045.json" \
  --scene-graph "$REPORTS/unified-scene-graph-v060.json" \
  --chronology "$REPORTS/chronology-evidence-v041.json" \
  --limit 150
```

`query` also supports `--text`, `--incoming`, and `--limit`. A character query uses curated literal aliases. `matched_aliases` means literal matches, **not** verified identity. `structure.relation=DOCUMENT_HEADING_INTERVAL_UNVERIFIED` describes a heading interval, not narrative chronology. `scene.status=NO_SCENE_NODE` is normal for chapter-form manuscripts. `chronology.document_date_references` may include unverified dates; `date_attribution_verified=false` means those dates have not been established as the event date.

Result fields include `interface_version`, `mode=narrative`, `matched_lines`, `returned_lines`, and `results`. Source evidence carries relative manuscript paths, line numbers and hashes where available. A query limit truncates returned records, not necessarily the total match count.

## Continuity query

```bash
REPORTS="$HOME/StoryArchitect-Staging/Combat-Cinderella/reports"
python3 story-architect/story_architect.py continuity \
  --snapshot "$REPORTS/banshee-v095-snapshot.json" \
  --ledger "$REPORTS/continuity-review-v098.json" \
  --anchor "$REPORTS/continuity-review-v098.anchor.json" \
  --subject Banshee --episode S02E07
```

`continuity` also supports `--incoming`, `--text`, `--case-id`, and `--limit`. Supply `--ledger` and `--anchor` together. The audit status and evidence provenance are independent of canon adjudication: `AUDIT_INTEGRITY_VERIFIED` and `provenance_status=VERIFIED` **do not** imply `canon_conflict_verified=true`. A case may remain `UNDER_REVIEW`.

**Integrity model:** SHA-256 comparisons, audit chain and independent anchor detect the tested kinds of tampering; this is not a signed or tamper-proof distributed ledger. The original manuscript is the evidence source.

## End-to-end acceptance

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

RC2 samples representative episodes across seasons and critical integrity paths. It is **not** a comprehensive semantic review of every line or a certification of story canon.

## Release process

See `RELEASE_CHECKLIST.md`. The release gate checks a clean tracked Git tree, required modules, a valid RC2 report with all nine expected checks, and the unit test suite. It does not create tags or write to the repository. Tags are created manually only after the gate succeeds.

## Safety and limitations

- Read-only analysis; canon promotion requires an explicit separate human review process.
- Unknown or unverified dates remain unverified; no timeline is inferred from document position.
- Byte-level provenance detects source changes; invalid UTF-8 is preserved or displayed safely, not silently repaired in the source.
- Review decisions and evidence provenance are different concepts.
- Local paths and JSON report files may contain private manuscripts; do not commit corpus files, snapshots, or review records unless you explicitly intend to publish them.
- `~/.llm-wiki/wiki` is outside the scope of all instructions in this package.
