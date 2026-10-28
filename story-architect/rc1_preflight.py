#!/usr/bin/env python3
"""CanonGuard v1.1 RC1: non-mutating release preflight."""
import argparse
import json
import pathlib
import re
import subprocess
import sys

MODULES = ('event_evidence.py', 'event_registry.py', 'character_participation.py',
           'participation_query.py', 'temporal_relationship.py', 'temporal_query.py',
           'cross_episode_link.py', 'cross_episode_query.py', 'story_intelligence.py')

def git(root, *args):
    p = subprocess.run(['git', '-C', str(root), *args], text=True, capture_output=True)
    return {'ok': p.returncode == 0, 'stdout': p.stdout.strip(), 'stderr': p.stderr.strip()}

def inspect(root):
    root = root.resolve()
    module_dir = root / 'story-architect'
    branch = git(root, 'branch', '--show-current')
    status = git(root, 'status', '--porcelain=v1', '--untracked-files=all')
    head = git(root, 'rev-parse', '--short', 'HEAD')
    files = {name: (module_dir / name).is_file() for name in MODULES}
    schemas = {}
    for name in ('event_evidence.py', 'character_participation.py', 'temporal_relationship.py', 'cross_episode_link.py', 'story_intelligence.py'):
        p = module_dir / name
        if p.is_file():
            content = p.read_text(encoding='utf-8')
            schemas[name] = sorted(set(re.findall(r'1\.1\.0-(?:alpha\d+|beta\d+|rc\d+)', content)))
    checks = {
        'git_repository': branch['ok'] and status['ok'] and head['ok'],
        'expected_branch': branch['stdout'] == 'develop/v1.1',
        'clean_worktree': status['ok'] and not status['stdout'],
        'required_modules_present': all(files.values()),
        'tests_directory_present': (module_dir / 'tests').is_dir(),
    }
    return {'checks': checks, 'passed': all(checks.values()), 'branch': branch['stdout'],
            'commit': head['stdout'], 'dirty_files': status['stdout'].splitlines(),
            'modules': files, 'schema_literals': schemas,
            'notes': ['Schema literals are reported for review; they are not automatically changed.',
                      'No Git writes, manuscript reads, or report writes are performed.']}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=pathlib.Path, default=pathlib.Path.cwd())
    p.add_argument('--allow-dirty', action='store_true', help='For preflight testing before commit only')
    a = p.parse_args(argv)
    report = inspect(a.repo)
    if a.allow_dirty:
        report['checks']['clean_worktree'] = True
        report['passed'] = all(report['checks'].values())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['passed'] else 2

if __name__ == '__main__':
    sys.exit(main())
