# CanonGuard v1.1 RC2 — Real Corpus Smoke Test

Opt-in, read-only, **limited-scope** smoke test against local real source files. It hashes all regular corpus files before and after, refuses symlinks, selects at most two nonempty UTF-8 `.md`, `.markdown`, or `.txt` sources, constructs **temporary mention-only source anchors** (not factual event claims), and invokes the existing Story Intelligence CLI with only the event registry. Temporary JSON is created outside the corpus and deleted after the run. No private source text or SHA-256 digests are printed in the output; relative paths are displayed.

## Run

```bash
python3 story-architect/rc2_corpus_smoke.py \
  --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" --limit 2
```

## Limits

- This does **not** run all four engines against real corpus data. That requires independently reviewed event, character, temporal, and cross-episode JSON registries.
- It does not extract story events or promote any canon.
- It refuses symlinks anywhere under the corpus and fails if the corpus changes during the run.
- The scanner reads/hashes all regular files to verify integrity; for very large corpora, this may take time.
- Files that are not UTF-8 or are empty are skipped; no conversion or repair is attempted.
- The temporary report is printed to stdout, not saved in the corpus.
- The pre/post hash check detects changes, but is not a substitute for OS-level read-only filesystem permissions or protection from concurrent writers.
