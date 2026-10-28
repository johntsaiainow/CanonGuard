# RC4-A — Schema Compatibility Readers

Guarded installer changes only four reader version checks. Legacy Alpha writers and report schema remain unchanged. No manuscript edits or canon promotion.

Install from repository root on clean develop/v1.1:

```bash
python3 story-architect/rc4a_install.py
python3 -m unittest discover -s story-architect/tests -p 'test_*.py'
python3 story-architect/rc3_four_engine_acceptance.py --incoming "$HOME/StoryArchitect-Staging/Combat-Cinderella/incoming" --seasons 1,2
git diff --check
git status --short
```

Do not commit until all tests and RC3 acceptance pass. No stable writers or schema migration included.
