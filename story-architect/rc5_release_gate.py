#!/usr/bin/env python3
"""RC5 read-only release gate. Writes optional manifest outside the corpus, exclusively."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def run(args):
    proc = subprocess.run(args, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def snapshot(root):
    if not root.is_dir():
        raise ValueError('incoming corpus missing')
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('symlink in incoming corpus: ' + str(path.relative_to(root)))
        if path.is_file():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--incoming', type=Path, required=True)
    parser.add_argument('--seasons', default='1,2')
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    base = Path(__file__).resolve().parent
    repo = base.parent
    corpus = args.incoming.resolve(strict=True)
    if args.manifest:
        destination = args.manifest.resolve()
        if destination == corpus or corpus in destination.parents:
            parser.error('manifest must be outside corpus')
        if args.manifest.exists():
            parser.error('manifest exists; refusing overwrite')
    branch_code, branch, _ = run(['git', '-C', str(repo), 'branch', '--show-current'])
    commit_code, commit, _ = run(['git', '-C', str(repo), 'rev-parse', '--short', 'HEAD'])
    if branch_code or commit_code or branch.strip() != 'develop/v1.1':
        parser.error('expected develop/v1.1 git repository')
    preflight = [sys.executable, str(base / 'rc1_preflight.py'), '--repo', str(repo)]
    pcode, pout, perr = run(preflight)
    try:
        p = json.loads(pout)
    except ValueError:
        p = {'passed': False, 'output': pout, 'error': perr}
    if pcode or not p.get('passed'):
        print(json.dumps({'rc5_status':'FAIL','gate':'preflight_before','details':p}, indent=2))
        return 2
    before = snapshot(corpus)
    tests = [sys.executable, '-m', 'unittest', 'discover', '-s', str(base / 'tests'), '-p', 'test_*.py', '-q']
    tcode, tout, terr = run(tests)
    count = re.search(r'Ran (\d+) tests?', terr)
    acceptance = [sys.executable, str(base / 'rc3_four_engine_acceptance.py'),
                  '--incoming', str(corpus), '--seasons', args.seasons]
    acode, aout, aerr = run(acceptance)
    try:
        accepted = json.loads(aout)
    except ValueError:
        accepted = {'rc3_status':'FAIL','stdout':aout[-1000:], 'stderr':aerr[-1000:]}
    after = snapshot(corpus)
    qcode, qout, qerr = run(preflight)
    try:
        final_preflight = json.loads(qout)
    except ValueError:
        final_preflight = {'passed':False, 'output':qout, 'error':qerr}
    passed = (tcode == 0 and acode == 0 and accepted.get('rc3_status') == 'PASS'
              and accepted.get('sha256_unchanged') is True
              and accepted.get('canon_confirmed') is False
              and accepted.get('identity_confirmed') is False
              and accepted.get('merge_performed') is False
              and before == after and qcode == 0 and final_preflight.get('passed') is True)
    result = {'rc5_status': 'PASS' if passed else 'FAIL',
              'branch': branch.strip(), 'commit': commit.strip(),
              'test_count': int(count.group(1)) if count else None,
              'unit_tests_passed': tcode == 0,
              'unit_test_tail': terr[-2500:] if tcode else '',
              'rc3_status': accepted.get('rc3_status'),
              'four_engine_cli_status': accepted.get('cli_status'),
              'corpus_file_count': len(before),
              'corpus_sha256_unchanged': before == after,
              'canon_confirmed': accepted.get('canon_confirmed'),
              'identity_confirmed': accepted.get('identity_confirmed'),
              'merge_performed': accepted.get('merge_performed'),
              'strict_preflight_after': final_preflight.get('passed')}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.manifest and passed:
        with args.manifest.open('x', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write('\n')
    return 0 if passed else 2

if __name__ == '__main__':
    raise SystemExit(main())
