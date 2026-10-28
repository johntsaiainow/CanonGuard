#!/usr/bin/env python3
"""RC4-A: guarded, idempotent source patch. Run from CanonGuard repo root."""
from pathlib import Path
import subprocess
import sys
root=Path.cwd()
base=root/'story-architect'
expected={
 'event_evidence.py':("registry.get('schema_version') != '1.1.0-alpha1'", "registry.get('schema_version') not in ('1.1.0-alpha1', '1.1.0')"),
 'character_participation.py':("graph.get('schema_version') != SCHEMA", "graph.get('schema_version') not in (SCHEMA, '1.1.0')"),
 'temporal_relationship.py':("graph.get('schema_version') != SCHEMA", "graph.get('schema_version') not in (SCHEMA, '1.1.0')"),
 'cross_episode_link.py':("graph.get('schema_version') != SCHEMA", "graph.get('schema_version') not in (SCHEMA, '1.1.0')"),
}
if not (root/'.git').exists():
    sys.exit('ERROR: run from CanonGuard repository root')
allowed_untracked = {
    'story-architect/README_RC4A.md',
    'story-architect/rc4a_install.py',
    'story-architect/tests/test_rc4a_schema_compatibility.py',
}
untracked_result = subprocess.run(
    ['git', 'ls-files', '--others', '--exclude-standard'],
    capture_output=True, text=True, check=True
)
untracked = set(untracked_result.stdout.splitlines())
tracked_dirty = (
    subprocess.run(['git', 'diff', '--quiet'], check=False).returncode != 0
    or subprocess.run(['git', 'diff', '--cached', '--quiet'], check=False).returncode != 0
)
if tracked_dirty or untracked - allowed_untracked:
    sys.exit('ERROR: unexpected working tree changes; no files changed')
if subprocess.run(['git','branch','--show-current'],capture_output=True,text=True).stdout.strip() != 'develop/v1.1':
    sys.exit('ERROR: expected develop/v1.1; no files changed')
changes={}
for name,(old,new) in expected.items():
    p=base/name
    source=p.read_text(encoding='utf-8')
    if source.count(old)!=1:
        sys.exit(f'ERROR: {name}: expected exactly one matching guard; no files changed')
    changes[p]=source.replace(old,new,1)
# No change to candidate schemas, registry writers, report schemas or canon policies.
for p,contents in changes.items():
    p.write_text(contents,encoding='utf-8')
print('RC4-A installed: 4 guarded reader changes; Alpha writers unchanged')
