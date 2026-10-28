# v1.0.0 Release Checklist

## 1. Review and stage

Install this package's four files into the repository:

- `README_STABLE.md` -> `story-architect/README.md` (review before replacing an existing README)
- `RELEASE_NOTES_v1.0.0.md` -> `story-architect/RELEASE_NOTES_v1.0.0.md`
- `RELEASE_CHECKLIST.md` -> `story-architect/RELEASE_CHECKLIST.md`
- `release_gate.py` -> `story-architect/release_gate.py`
- `test_release_gate.py` -> `story-architect/tests/test_release_gate.py`

Check pending code and staged changes; do not accidentally include manuscript files or reports:

```bash
git status --short
git diff --check
git diff --cached --check
git diff --stat
```

Commit all intended RC1 Phase 2, RC1 Phase 3, RC2 and release documentation changes. **The release gate requires a clean tree, including no untracked files.** Move temporary backups out of the repo rather than committing them.

## 2. Run gate

```bash
cd ~/Projects/CanonGuard || exit 1
REPORTS="$HOME/StoryArchitect-Staging/Combat-Cinderella/reports"
python3 story-architect/release_gate.py \
  --repo "$PWD" \
  --report "$REPORTS/rc2-e2e-report.json" \
  --min-tests 193
```

The minimum 193 reflects 188 previously passing tests plus five new release-gate tests. The gate is fail-closed: a missing/invalid report, missing expected check, dirty Git tree, missing required module or failing tests causes `FAIL` and exit status 1.

**Important:** the gate checks the saved RC2 report; for a fresh acceptance record rerun `rc2_e2e.py` with the commands in README before invoking the gate. A report from an earlier corpus revision cannot prove current corpus integrity; retain the report together with corpus/index hashes if you need long-term reproducibility.

## 3. Tag only after PASS

```bash
git status --porcelain
git tag --list v1.0.0
git log -1 --oneline
# If clean, release gate PASS, and no v1.0.0 tag exists:
git tag -a v1.0.0 -m 'CanonGuard Story Architect v1.0.0 stable'
git show --no-patch --format=fuller v1.0.0
# Optional, only after reviewing remote and intended publication:
# git push origin main
# git push origin v1.0.0
```

Never overwrite an existing public release tag automatically. The package does not create a tag or push anything.

## 4. Final checks

- Confirm version tag points to the intended commit.
- Confirm no private manuscripts or audit snapshots are included in the Git commit.
- Confirm README usage and E2E instructions match the actual CLI.
- Record the exact E2E report, Git commit SHA and source/index inventory used for release.
