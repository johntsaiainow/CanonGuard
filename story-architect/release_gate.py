#!/usr/bin/env python3
"""Fail-closed CanonGuard v1.0.0 release gate; never writes to repository or creates tags."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

EXPECTED_CHECKS = {
    'S01E01_CHAPTER_AND_CHARACTER', 'CROSS_SEASON_NARRATIVE',
    'CANONICAL_SCENE_LOOKUP', 'INVALID_UTF8_RECOVERY',
    'AUDITED_CONTINUITY_PROVENANCE', 'REJECT_TAMPERED_SNAPSHOT',
    'REJECT_TAMPERED_LEDGER', 'REJECT_TAMPERED_ANCHOR',
    'READ_ONLY_SOURCE_AND_INDEX_INTEGRITY',
}
REQUIRED_FILES = [
    'story-architect/story_architect.py',
    'story-architect/narrative_federation.py',
    'story-architect/narrative_schema_adapter.py',
    'story-architect/unified_story_query.py',
    'story-architect/rc2_e2e.py',
    'story-architect/tests/test_story_architect_cli.py',
    'story-architect/tests/test_rc2_e2e.py',
]


def command(*args, cwd):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=False)


def validate_report(report):
    failures = []
    if report.get('version') != '1.0-rc2-e2e':
        failures.append('unexpected E2E report version')
    checks = report.get('checks')
    if not isinstance(checks, list):
        return ['E2E checks missing or invalid']
    names = [c.get('name') for c in checks if isinstance(c, dict)]
    if len(names) != len(set(names)):
        failures.append('duplicate E2E check names')
    missing = EXPECTED_CHECKS - set(names)
    if missing:
        failures.append('missing E2E checks: ' + ', '.join(sorted(missing)))
    for c in checks:
        if not isinstance(c, dict) or c.get('status') != 'PASS':
            failures.append('non-PASS E2E check: ' + str(c))
    counts = report.get('summary', {})
    if counts.get('FAIL') != 0 or counts.get('SKIP') != 0 or counts.get('PASS') != len(checks):
        failures.append('E2E summary inconsistent with checks')
    if report.get('read_only') is not True:
        failures.append('read_only is not true')
    integrity = next((c for c in checks if isinstance(c, dict) and c.get('name') == 'READ_ONLY_SOURCE_AND_INDEX_INTEGRITY'), {})
    if integrity.get('detail', {}).get('files_checked', 0) <= 0:
        failures.append('read-only file inventory empty')
    return failures


def evaluate(repo, report_path, min_tests):
    failures = []
    git = command('git', 'rev-parse', '--show-toplevel', cwd=repo)
    if git.returncode != 0 or Path(git.stdout.strip()).resolve() != repo.resolve():
        return ['path is not the Git repository root']
    status = command('git', 'status', '--porcelain', '--untracked-files=all', cwd=repo)
    if status.returncode != 0 or status.stdout.strip():
        failures.append('Git working tree is not clean (includes untracked files)')
    for name in REQUIRED_FILES:
        if not (repo / name).is_file():
            failures.append('required file missing: ' + name)
        tracked = command('git', 'ls-files', '--error-unmatch', '--', name, cwd=repo)
        if tracked.returncode != 0:
            failures.append('required file not tracked: ' + name)
    try:
        report = json.loads(report_path.read_text(encoding='utf-8'))
        failures.extend(validate_report(report))
    except (OSError, ValueError) as exc:
        failures.append('cannot read E2E report: ' + str(exc))
    # Run actual suite; never infer success solely from previously pasted output.
    tests = command(sys.executable, '-m', 'unittest', 'discover', '-s', 'story-architect/tests', '-p', 'test_*.py', '-q', cwd=repo)
    if tests.returncode != 0:
        failures.append('unit test suite failed: ' + tests.stderr[-1200:])
    else:
        import re
        match = re.search(r'Ran (\d+) tests?', tests.stderr + tests.stdout)
        if not match or int(match.group(1)) < min_tests:
            failures.append('unit test count below minimum ' + str(min_tests))
    return failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--min-tests', type=int, default=188)
    args = parser.parse_args(argv)
    failures = evaluate(args.repo.resolve(), args.report.resolve(), args.min_tests)
    print(json.dumps({'release': 'v1.0.0', 'status': 'FAIL' if failures else 'PASS',
                      'failures': failures, 'tag_created': False}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
