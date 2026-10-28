#!/usr/bin/env python3
"""RC3: four-engine CLI mechanics with real episode anchors, never story assertions."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from rc2_corpus_smoke import episode_samples, snapshot
from event_evidence import make_evidence, candidate, new_registry
from character_participation import make_link as p_link, new_graph as p_graph
from temporal_relationship import make_link as t_link, new_graph as t_graph
from cross_episode_link import make_link as x_link, new_graph as x_graph


def run(incoming, seasons=(1, 2)):
    root = Path(incoming).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('incoming must be a directory')
    if len(seasons) != 2 or len(set(seasons)) != 2:
        raise ValueError('exactly two distinct seasons required')
    before = snapshot(root)
    selected, _, counts = episode_samples(root, seasons, 1)
    if len(selected) != 2 or selected[0][1] == selected[1][1]:
        raise ValueError('two distinct episode keys required')
    anchors = [make_evidence(root, rel, 1) for rel, _ in selected]
    events = new_registry([
        candidate(root, event_id=f'rc3_fixture_{i}', summary='Synthetic source anchor, not a narrative event',
                  evidence=anchor, evidence_kind='mention', episode_key=key)
        for i, (anchor, (_, key)) in enumerate(zip(anchors, selected), 1)
    ])
    chars = {'characters': [{'character_id': 'rc3_synthetic_character',
                             'canonical_name': 'RC3 Synthetic Test Identity',
                             'aliases': ['RC3 Synthetic Test Identity']}]}
    participation = p_graph([p_link(link_id='rc3_p', event_id='rc3_fixture_1',
                                    character_id='rc3_synthetic_character', relation='mentioned',
                                    evidence=anchors[0], review_note='Synthetic API fixture, not character appearance')])
    temporal = t_graph([t_link(link_id='rc3_t', left_event_id='rc3_fixture_1',
                               right_event_id='rc3_fixture_2', relation='UNKNOWN', evidence=anchors[0],
                               review_note='No story chronology asserted')])
    cross = x_graph([x_link(link_id='rc3_x', left_event_id='rc3_fixture_1',
                            right_event_id='rc3_fixture_2', relation='RELATED_EVENT',
                            left_evidence=anchors[0], right_evidence=anchors[1],
                            review_note='Artificial relationship solely to exercise API')])
    with tempfile.TemporaryDirectory(prefix='canonguard-rc3-') as directory:
        temp = Path(directory)
        fixtures = {'events': events, 'characters': chars, 'participation': participation,
                    'temporal': temporal, 'cross': cross}
        for name, value in fixtures.items():
            (temp / (name + '.json')).write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
        cli = Path(__file__).with_name('story_intelligence.py')
        proc = subprocess.run([sys.executable, str(cli), '--incoming', str(root),
                               '--events', str(temp / 'events.json'),
                               '--characters', str(temp / 'characters.json'),
                               '--participation', str(temp / 'participation.json'),
                               '--temporal', str(temp / 'temporal.json'),
                               '--cross-episode', str(temp / 'cross.json')],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            raise ValueError('four-engine CLI failed: ' + proc.stderr.strip())
        report = json.loads(proc.stdout)
    expected = {'events', 'participation', 'temporal', 'cross_episode'}
    if (report['summary']['status'] != 'VERIFIED' or report['summary']['module_count'] != 4
            or set(report['validations']) != expected or report['skipped']
            or not all(v['all_verified'] for v in report['validations'].values())
            or report['validations']['temporal']['review_required']
            or report['validations']['cross_episode']['review_required']):
        raise ValueError('unexpected four-engine validation report')
    p = report['validations']['participation']['results'][0]
    t = report['validations']['temporal']['results'][0]
    x = report['validations']['cross_episode']['results'][0]
    if (p['canon_confirmed'] is not False or t['canon_confirmed'] is not False
            or x['canon_confirmed'] is not False or x['identity_confirmed'] is not False
            or x['merge_performed'] is not False
            or report['policy']['automatic_canon_mutation'] is not False
            or report['policy']['verified_evidence_is_canon'] is not False):
        raise ValueError('unsafe canon or identity promotion')
    after = snapshot(root)
    if before != after:
        raise ValueError('CORPUS INTEGRITY FAILED: source files changed')
    return {'rc3_status': 'PASS', 'scope': 'four_engine_real_anchor_synthetic_relations',
            'full_four_engine_validation': True, 'real_narrative_relationships_validated': False,
            'corpus_file_count': len(before),
            'episode_samples': [{'source_path': path, 'episode_key': key} for path, key in selected],
            'synthetic_character_count': 1, 'synthetic_relation_count': 3,
            'cli_status': 'VERIFIED', 'cli_module_count': 4,
            'sha256_unchanged': True, 'canon_confirmed': False,
            'identity_confirmed': False, 'merge_performed': False,
            'story_relation_asserted': False,
            'note': 'Verified provenance and integration only; synthetic relationships are not story facts.'}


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
        print('rc3_four_engine_acceptance: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
