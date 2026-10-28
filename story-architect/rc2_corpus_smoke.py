#!/usr/bin/env python3
"""RC2 opt-in real-corpus smoke test. Never edits the corpus or repository."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from event_evidence import make_evidence, candidate, new_registry

SUPPORTED = {'.md', '.markdown', '.txt'}
EPISODE = re.compile(r'(?i)(?:S\s*0*(\d+)\s*[-_ ]?E\s*0*(\d+))')


def snapshot(root):
    """Hash all regular corpus files; reject symlinks rather than following them."""
    hashes = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('symlink inside corpus: ' + str(path))
        if path.is_file():
            hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def sample(root, limit):
    found = []
    skipped = {'unsupported': 0, 'non_utf8': 0, 'empty': 0}
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        if path.suffix.lower() not in SUPPORTED:
            skipped['unsupported'] += 1
            continue
        try:
            data = path.read_bytes()
            data.decode('utf-8', errors='strict')
        except UnicodeError:
            skipped['non_utf8'] += 1
            continue
        lines = data.splitlines()
        if not lines:
            skipped['empty'] += 1
            continue
        rel = path.relative_to(root).as_posix()
        episode = EPISODE.search(rel)
        key = 'S%02dE%02d' % (int(episode.group(1)), int(episode.group(2))) if episode else None
        found.append((rel, key))
        if len(found) >= limit:
            break
    return found, skipped



EPISODE_FILENAME = re.compile(r'(?i)^S0*(\d+)E0*(\d+)(?=\s*[-.]|$)')
SEASON_DIRECTORY = re.compile(r'^Season-(\d+)$')


def episode_samples(root, seasons=(1, 2), limit_per_season=3):
    """Select actual episode files from matching season directories, never planning docs."""
    if not seasons or any(type(s) is not int or s < 0 for s in seasons):
        raise ValueError('seasons must be nonempty nonnegative integers')
    if not 1 <= limit_per_season <= 10:
        raise ValueError('limit-per-season must be between 1 and 10')
    chosen = []
    skipped = {'unsupported': 0, 'non_utf8': 0, 'empty': 0}
    counts = {}
    for season in dict.fromkeys(seasons):
        directory = root / ('Season-%d' % season)
        if not directory.is_dir() or directory.is_symlink():
            raise ValueError('season directory missing or invalid: Season-%d' % season)
        candidates = []
        for path in sorted(directory.iterdir()):
            if not path.is_file() or path.is_symlink():
                continue
            match = EPISODE_FILENAME.match(path.name)
            if not match or int(match.group(1)) != season:
                continue
            if path.suffix.lower() not in SUPPORTED:
                skipped['unsupported'] += 1
                continue
            candidates.append((int(match.group(2)), path))
        count = 0
        for episode_number, path in sorted(candidates, key=lambda item: (item[0], item[1].name)):
            try:
                data = path.read_bytes()
                data.decode('utf-8', errors='strict')
            except UnicodeError:
                skipped['non_utf8'] += 1
                continue
            if not data.splitlines():
                skipped['empty'] += 1
                continue
            chosen.append((path.relative_to(root).as_posix(),
                           'S%02dE%02d' % (season, episode_number)))
            count += 1
            if count == limit_per_season:
                break
        counts[str(season)] = count
        if count != limit_per_season:
            raise ValueError('insufficient eligible episodes in Season-%d: %d/%d' %
                             (season, count, limit_per_season))
    return chosen, skipped, counts

def run(incoming, limit=2, *, episode_only=False, seasons=(1, 2), limit_per_season=3):
    root = Path(incoming).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('incoming must be a directory')
    if not 1 <= limit <= 10:
        raise ValueError('sample limit must be between 1 and 10')
    before = snapshot(root)
    if episode_only:
        selected, skipped, season_counts = episode_samples(root, seasons, limit_per_season)
    else:
        selected, skipped = sample(root, limit)
        season_counts = None
    if not selected:
        raise ValueError('no eligible nonempty UTF-8 Markdown/text files found')
    events = []
    for index, (rel, key) in enumerate(selected, 1):
        evidence = make_evidence(root, rel, 1)
        events.append(candidate(root, event_id='rc2_sample_%02d' % index,
                                summary='RC2 source anchor only; no event claim',
                                evidence=evidence, evidence_kind='mention', episode_key=key))
    with tempfile.TemporaryDirectory(prefix='canonguard-rc2-') as directory:
        registry = Path(directory) / 'events.json'
        registry.write_text(json.dumps(new_registry(events), ensure_ascii=False), encoding='utf-8')
        cli = Path(__file__).with_name('story_intelligence.py')
        proc = subprocess.run([sys.executable, str(cli), '--incoming', str(root),
                               '--events', str(registry)], capture_output=True, text=True)
        if proc.returncode != 0:
            raise ValueError('story intelligence CLI failed: ' + proc.stderr.strip())
        report = json.loads(proc.stdout)
    after = snapshot(root)
    if before != after:
        raise ValueError('CORPUS INTEGRITY FAILED: files changed during test')
    if report['summary']['status'] != 'VERIFIED' or report['summary']['module_count'] != 1:
        raise ValueError('unexpected CLI result')
    result = {'rc2_status': 'PASS', 'scope': ('episode_evidence_only' if episode_only else 'event_evidence_only'),
            'full_four_engine_validation': False,
            'corpus_file_count': len(before), 'sample_count': len(selected),
            'samples': [{'source_path': rel, 'episode_key': key} for rel, key in selected],
            'skipped_during_sampling': skipped, 'sha256_unchanged': True,
            'cli_status': report['summary']['status'],
            'canon_confirmed': False,
            'note': 'Source anchors are not claims that story events occurred.'}
    if episode_only:
        result['season_counts'] = season_counts
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', required=True, type=Path)
    parser.add_argument('--limit', type=int, default=2)
    parser.add_argument('--episode-only', action='store_true')
    parser.add_argument('--seasons', default='1,2', help='Comma-separated season numbers')
    parser.add_argument('--limit-per-season', type=int, default=3)
    args = parser.parse_args(argv)
    try:
        seasons = tuple(int(value.strip()) for value in args.seasons.split(','))
        print(json.dumps(run(args.incoming, args.limit, episode_only=args.episode_only,
                             seasons=seasons, limit_per_season=args.limit_per_season),
                         ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('rc2_corpus_smoke: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
