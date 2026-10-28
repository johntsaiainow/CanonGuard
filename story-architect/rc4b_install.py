#!/usr/bin/env python3
"""RC4-B atomic guarded installer; generated against commit 4ebdb59."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root = Path.cwd()
base = root / 'story-architect'
payload = Path(__file__).with_name('rc4b_payload.json')
allowed = {
    'story-architect/rc4b_install.py',
    'story-architect/rc4b_payload.json',
    'story-architect/README_RC4B.md',
    'story-architect/tests/test_rc4b_stable_schema.py',
}
def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True).stdout.strip()
if not (root / '.git').exists() or git('branch','--show-current') != 'develop/v1.1':
    sys.exit('ERROR: wrong repository or branch')
if git('rev-parse','--short','HEAD') != '4ebdb59':
    sys.exit('ERROR: expected RC4-A baseline commit 4ebdb59')
if subprocess.run(['git','diff','--quiet']).returncode or subprocess.run(['git','diff','--cached','--quiet']).returncode:
    sys.exit('ERROR: tracked files dirty')
unknown = set(git('ls-files','--others','--exclude-standard').splitlines()) - allowed
if unknown:
    sys.exit('ERROR: unexpected untracked files: ' + ', '.join(sorted(unknown)))
patches = json.loads(payload.read_text(encoding='utf-8'))
for name, spec in patches.items():
    path = base / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != spec['before_sha256']:
        sys.exit('ERROR: source mismatch for ' + name + '; no changes made')
for name, spec in patches.items():
    (base / name).write_text(spec['after'], encoding='utf-8')
print('RC4-B installed: stable writers, nested schema guards, stable reports')
