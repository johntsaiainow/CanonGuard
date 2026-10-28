#!/usr/bin/env python3
"""V0.6 Phase 1: conservative, read-only scene-boundary resolution overlay."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def resolve(discovery, canonical):
    scenes = canonical['scenes']
    by_file = defaultdict(list)
    for scene in scenes:
        by_file[(scene['episode_key'], scene['source_path'])].append(scene)
    for values in by_file.values():
        values.sort(key=lambda x: x['source_line'])

    resolved = []
    for c in discovery['scene_candidates']:
        key = (c['episode_key'], c['source_path'])
        start = c['source_line']
        end = c.get('tentative_end_exclusive')
        next_heading = c.get('next_heading_line')
        next_canonical = c.get('next_canonical_line')
        if not isinstance(start, int) or start < 1:
            raise ValueError(f'invalid source start: {c.get("candidate_id")}')
        if end is not None and (not isinstance(end, int) or end <= start):
            raise ValueError(f'invalid tentative boundary: {c["candidate_id"]}')
        if end is not None:
            if end not in (next_heading, next_canonical):
                raise ValueError(f'unsupported end boundary: {c["candidate_id"]}')
        existing_at_start = [s['scene_id'] for s in by_file[key] if s['source_line'] == start]
        existing_inside = [s['scene_id'] for s in by_file[key]
                           if s['source_line'] > start and (end is None or s['source_line'] < end)]
        if existing_at_start:
            relation = 'EXISTING_SCENE_SAME_START_REVIEW'
        elif existing_inside:
            relation = 'CANONICAL_START_WITHIN_PROPOSED_RANGE_REVIEW'
        elif end is None:
            relation = 'OPEN_ENDED_REVIEW'
        elif end == next_canonical and (next_heading is None or next_canonical <= next_heading):
            relation = 'ENDS_AT_EXISTING_CANONICAL_START'
        else:
            relation = 'ENDS_AT_NEXT_NUMBERED_HEADING'
        resolved.append({
            'candidate_id': c['candidate_id'],
            'episode_key': c['episode_key'],
            'source_path': c['source_path'],
            'start_line': start,
            'end_line_exclusive_proposed': end,
            'start_evidence': {'heading_raw': c['heading_raw'], 'source_line': start},
            'end_evidence': {'next_heading_line': next_heading, 'next_canonical_line': next_canonical},
            'boundary_relation': relation,
            'existing_scene_ids_in_range': existing_at_start + existing_inside,
            'content_marker': c.get('content_marker'),
            'canonical_scene_id': None,
            'start_verified': False,
            'end_verified': False,
            'review_required': True,
        })

    alignment_reviews = []
    for a in discovery['heading_alignment_proposals']:
        key = (a['episode_key'], a['source_path'])
        proposed = a.get('proposed_canonical_scene_id')
        matching = [s for s in by_file[key] if s['scene_id'] == proposed]
        distance = matching[0]['source_line'] - a['source_line'] if len(matching) == 1 else None
        alignment_reviews.append({
            'candidate_id': a['candidate_id'],
            'source_path': a['source_path'],
            'heading_line': a['source_line'],
            'proposed_canonical_scene_id': proposed,
            'distance_lines': distance,
            'relation': 'NEARBY_START_UNVERIFIED' if distance is not None and 1 < distance <= 5 else 'INVALID_ALIGNMENT_REVIEW',
            'alignment_applied': False,
            'review_required': True,
        })

    candidate_ids = [r['candidate_id'] for r in resolved + alignment_reviews]
    if len(candidate_ids) != len(set(candidate_ids)):
        raise ValueError('duplicate candidate IDs')
    if len(resolved) != len(discovery['scene_candidates']):
        raise AssertionError('candidate loss')
    if len(alignment_reviews) != len(discovery['heading_alignment_proposals']):
        raise AssertionError('alignment loss')
    return {
        'version': '0.6-phase1',
        'policy': {'read_only': True, 'automatic_canon_mutation': False,
                   'automatic_story_chronology': False, 'overlay_applied': False,
                   'proposed_end_is_verified': False},
        'summary': {'canonical_scenes_input': len(scenes),
                    'scene_candidates': len(resolved),
                    'alignment_reviews': len(alignment_reviews),
                    'boundary_relations': dict(sorted(Counter(x['boundary_relation'] for x in resolved).items())),
                    'alignment_relations': dict(sorted(Counter(x['relation'] for x in alignment_reviews).items()))},
        'boundary_candidates': resolved,
        'alignment_reviews': alignment_reviews,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reports', type=Path, default=Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/reports')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    discovery = json.loads((args.reports / 'scene-boundary-candidates-v053.json').read_text(encoding='utf-8'))
    canonical = json.loads((args.reports / 'canonical-scene-v044.json').read_text(encoding='utf-8'))
    result = resolve(discovery, canonical)
    target = args.output or args.reports / 'scene-boundary-resolution-v060.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result['summary'], ensure_ascii=False, indent=2))
    print('Report:', target)


if __name__ == '__main__':
    main()
