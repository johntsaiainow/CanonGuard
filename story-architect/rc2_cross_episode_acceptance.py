#!/usr/bin/env python3
"""RC2-E3: read-only real-source cross-episode *mechanics* acceptance.

All proposed links are deliberately artificial test fixtures, NOT story claims.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from rc2_corpus_smoke import episode_samples, snapshot
from event_evidence import make_evidence, candidate, new_registry
from cross_episode_link import make_link, new_graph, validate_graph


def run(incoming, seasons=(1, 2)):
    root = Path(incoming).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('incoming must be a directory')
    if len(seasons) != 2 or len(set(seasons)) != 2:
        raise ValueError('exactly two distinct seasons are required')
    before = snapshot(root)
    selected, skipped, counts = episode_samples(root, seasons, 1)
    if len(selected) != 2 or selected[0][1] == selected[1][1]:
        raise ValueError('expected two distinct episode keys')
    events = []
    for i, (path, key) in enumerate(selected, 1):
        anchor = make_evidence(root, path, 1)
        events.append(candidate(root, event_id=f'rc2e3_fixture_{i}',
                                summary='Artificial anchor fixture; NOT a story event',
                                evidence=anchor, evidence_kind='mention', episode_key=key))
    registry = new_registry(events)
    a, b = events
    # This relation is an explicitly synthetic test input. It is NOT inferred from the manuscripts.
    link = make_link(link_id='rc2e3_fixture_link', left_event_id=a['event_id'],
                     right_event_id=b['event_id'], relation='RELATED_EVENT',
                     left_evidence=a['evidence'][0], right_evidence=b['evidence'][0],
                     review_note='Synthetic relationship for engine mechanics only; no narrative assertion')
    graph = new_graph([link])
    cross = validate_graph(root, graph, registry)
    if not cross['all_verified'] or cross['link_count'] != 1:
        raise ValueError('cross-episode evidence validation failed')
    row = cross['results'][0]
    if (row['canon_confirmed'] is not False or row['identity_confirmed'] is not False
            or row['merge_performed'] is not False or row['status'] != 'candidate'):
        raise ValueError('unsafe cross-episode promotion')
    with tempfile.TemporaryDirectory(prefix='canonguard-rc2e3-') as tmp:
        tmp = Path(tmp)
        events_path, graph_path = tmp / 'events.json', tmp / 'cross.json'
        events_path.write_text(json.dumps(registry, ensure_ascii=False), encoding='utf-8')
        graph_path.write_text(json.dumps(graph, ensure_ascii=False), encoding='utf-8')
        cli = Path(__file__).with_name('story_intelligence.py')
        proc = subprocess.run([sys.executable, str(cli), '--incoming', str(root),
                               '--events', str(events_path), '--cross-episode', str(graph_path)],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            raise ValueError('Story Intelligence CLI failed: ' + proc.stderr.strip())
        report = json.loads(proc.stdout)
    if (report['summary']['status'] != 'VERIFIED'
            or report['summary']['module_count'] != 2
            or report['validations']['cross_episode']['link_count'] != 1):
        raise ValueError('unexpected Story Intelligence report')
    after = snapshot(root)
    if before != after:
        raise ValueError('CORPUS INTEGRITY FAILED: files changed during test')
    return {'rc2e3_status': 'PASS', 'scope': 'cross_episode_mechanics_only',
            'full_four_engine_validation': False, 'corpus_file_count': len(before),
            'episode_samples': [{'source_path': p, 'episode_key': k} for p, k in selected],
            'synthetic_link_count': 1, 'cross_episode_evidence_verified': True,
            'cli_status': 'VERIFIED', 'cli_module_count': 2,
            'sha256_unchanged': True, 'canon_confirmed': False,
            'identity_confirmed': False, 'merge_performed': False,
            'story_relation_asserted': False,
            'note': 'Synthetic link verifies mechanics only; no actual narrative relationship is claimed.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', type=Path, required=True)
    parser.add_argument('--seasons', default='1,2')
    args = parser.parse_args(argv)
    try:
        seasons = tuple(int(s.strip()) for s in args.seasons.split(','))
        print(json.dumps(run(args.incoming, seasons), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('rc2_cross_episode_acceptance: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
