# CanonGuard v1.1 — RC1 Release Engineering Preflight

This package performs a **read-only release preflight**. It does not change Git state, manuscripts, evidence registries, schemas, or existing reports. It reports the current branch, commit, tracked/untracked working-tree changes, presence of the nine v1.1 Python modules, and embedded schema literals. It does **not** claim that the real manuscript corpus has been tested.

## Run

```bash
python3 story-architect/rc1_preflight.py --repo . --allow-dirty
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
```

`--allow-dirty` is only for inspecting the repository before committing the preflight script. After committing, run without `--allow-dirty`; a clean worktree is required. Exit code `0` means checks pass, `2` means a preflight gate failed. This script does not execute tests itself.

## Release gates

1. Commit preflight additions only after full regression passes.
2. Re-run preflight without `--allow-dirty` on a clean branch.
3. Confirm README, installation process, and CLI help against actual repository contents.
4. Review schema versioning before any migration; do not rewrite stored JSON automatically.
5. Run RC2 against a controlled real-corpus sample without changing source manuscripts.
6. Only then decide whether to tag or merge into `main`.
