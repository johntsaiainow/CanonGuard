#!/usr/bin/env python3
"""V0.5.3 read-only heading coverage candidate overlay."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HEADING_RE = re.compile(r'^\s*#{1,6}\s*SCENE\s+(\d+[A-Z]?)\b', re.I)
INTERCUT_RE = re.compile(r'^\s*(?:\*\*)?INTERCUT\b', re.I)
MONTAGE_RE = re.compile(r'^\s*(?:\*\*)?MONTAGE\b', re.I)


def discover(canonical, structural, incoming):
    scenes_by_file = defaultdict(list)
    nodes_by_file = defaultdict(list)
    for scene in canonical['scenes']:
        scenes_by_file[(scene['episode_key'], scene['source_path'])].append(scene)
    for node in structural['nodes']:
        nodes_by_file[(node['episode_key'], node['source_path'])].append(node)
    for values in scenes_by_file.values():
        values.sort(key=lambda s: s['source_line'])
    for values in nodes_by_file.values():
        values.sort(key=lambda n: n['source_line'])

    counts = Counter()
    candidates = []
    alignments = []
    source_cache = {}
    ids = set()

    for key in sorted(nodes_by_file):
        scenes = scenes_by_file[key]
        nodes = nodes_by_file[key]
        path = Path(key[1])
        source = path if path.is_absolute() else incoming / path
        for node in nodes:
            heading = node.get('heading_raw', '')
            match = HEADING_RE.match(heading)
            if not match:
                continue
            counts['numbered_headings'] += 1
            line = node['source_line']
            if any(s['source_line'] == line for s in scenes):
                counts['exact'] += 1
                continue
            if any(s['source_line'] == line + 1 for s in scenes):
                counts['adjacent'] += 1
                continue
            counts['uncovered'] += 1
            next_scene = next((s for s in scenes if s['source_line'] > line), None)
            gap = next_scene['source_line'] - line if next_scene else None
            if not source.is_file():
                category = 'SOURCE_MISSING'
            elif not scenes:
                category = 'HEADING_ONLY_EPISODE'
            elif gap is not None and gap <= 5:
                category = 'NEARBY_CANONICAL_SCENE'
            else:
                category = 'BOUNDARY_REVIEW_REQUIRED'
            counts[category] += 1
            candidate_id = f'{key[0]}-HSC-L{line}'
            if candidate_id in ids:
                raise ValueError(f'duplicate candidate ID: {candidate_id}')
            ids.add(candidate_id)

            next_heading = next((n for n in nodes if n['source_line'] > line and HEADING_RE.match(n.get('heading_raw', ''))), None)
            next_heading_line = next_heading['source_line'] if next_heading else None
            next_canonical_line = next_scene['source_line'] if next_scene else None
            boundaries = [v for v in (next_heading_line, next_canonical_line) if v is not None]
            tentative_end_exclusive = min(boundaries) if boundaries else None

            excerpt = None
            marker = 'UNINSPECTED'
            if source.is_file():
                if source not in source_cache:
                    source_cache[source] = source.read_bytes().splitlines()
                raw_lines = source_cache[source]
                if 1 <= line <= len(raw_lines):
                    # Keep line numbering byte-preserving; decoding is for display only.
                    following = [b.decode('utf-8', errors='replace').strip() for b in raw_lines[line:min(len(raw_lines), line + 8)]]
                    following = [s for s in following if s]
                    if following:
                        excerpt = following[0][:180]
                        if INTERCUT_RE.match(excerpt):
                            marker = 'INTERCUT'
                        elif MONTAGE_RE.match(excerpt):
                            marker = 'MONTAGE'
                        else:
                            marker = 'NARRATIVE_OR_OTHER'
                    else:
                        marker = 'NO_CONTENT_IN_PREVIEW'
                else:
                    marker = 'SOURCE_LINE_OUT_OF_RANGE'

            base = {
                'candidate_id': candidate_id,
                'episode_key': key[0],
                'source_path': key[1],
                'source_line': line,
                'scene_number_raw': match.group(1),
                'heading_raw': heading,
                'coverage_category': category,
                'first_content_preview': excerpt,
                'content_marker': marker,
                'next_heading_line': next_heading_line,
                'next_canonical_scene_id': next_scene['scene_id'] if next_scene else None,
                'next_canonical_line': next_canonical_line,
                'tentative_end_exclusive': tentative_end_exclusive,
                'boundary_status': 'START_HEADING_FOUND_END_UNVERIFIED',
                'review_required': True,
                'verified': False,
            }
            if category == 'NEARBY_CANONICAL_SCENE':
                alignments.append({**base, 'proposal_type': 'HEADING_ALIGNMENT_PROPOSAL', 'proposed_canonical_scene_id': next_scene['scene_id'], 'alignment_applied': False})
            else:
                candidates.append({**base, 'candidate_type': marker, 'canonical_scene_id': None})

    if counts['numbered_headings'] != counts['exact'] + counts['adjacent'] + counts['uncovered']:
        raise AssertionError('coverage accounting mismatch')
    if counts['uncovered'] != len(candidates) + len(alignments):
        raise AssertionError('overlay accounting mismatch')
    return {
        'version': '0.5.3',
        'policy': {'read_only': True, 'automatic_canon_mutation': False, 'automatic_story_chronology': False, 'overlay_applied': False},
        'summary': {'canonical_scenes_input': len(canonical['scenes']), 'numbered_headings': counts['numbered_headings'], 'exact': counts['exact'], 'adjacent': counts['adjacent'], 'uncovered': counts['uncovered'], 'categories': {k: counts[k] for k in ('HEADING_ONLY_EPISODE', 'NEARBY_CANONICAL_SCENE', 'BOUNDARY_REVIEW_REQUIRED', 'SOURCE_MISSING')}, 'scene_candidates': len(candidates), 'alignment_proposals': len(alignments)},
        'scene_candidates': candidates,
        'heading_alignment_proposals': alignments,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reports', type=Path, default=Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/reports')
    parser.add_argument('--incoming', type=Path, default=Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    canonical = json.loads((args.reports / 'canonical-scene-v044.json').read_text(encoding='utf-8'))
    structural = json.loads((args.reports / 'structural-index-v045.json').read_text(encoding='utf-8'))
    result = discover(canonical, structural, args.incoming)
    target = args.output or args.reports / 'scene-boundary-candidates-v053.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result['summary'], ensure_ascii=False, indent=2))
    print('Report:', target)


if __name__ == '__main__':
    main()
