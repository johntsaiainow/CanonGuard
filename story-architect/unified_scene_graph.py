#!/usr/bin/env python3
"""Read-only unified scene graph overlay. Never promotes candidates to canon."""
import argparse
import json
from collections import Counter
from pathlib import Path

POLICY = {'read_only': True, 'automatic_canon_mutation': False,
          'automatic_story_chronology': False, 'overlay_applied': False}


def build(canonical, graph, boundary):
    scenes = canonical['scenes']
    original_edges = graph.get('edges')
    if not isinstance(original_edges, list):
        raise ValueError('scene graph must contain an edges list; inspect input schema')
    canon_ids = [s['scene_id'] for s in scenes]
    if len(set(canon_ids)) != len(canon_ids):
        raise ValueError('duplicate canonical scene IDs')
    original_next = [e for e in original_edges if e.get('relation', e.get('edge_type', e.get('type'))) == 'DOCUMENT_NEXT']
    if not original_next and original_edges:
        raise ValueError('DOCUMENT_NEXT edge type not recognized; inspect input schema')
    if len(original_next) != len(original_edges):
        raise ValueError('unexpected non-DOCUMENT_NEXT canonical edges; review required')
    if len(original_next) != 860:
        raise ValueError(f'expected 860 DOCUMENT_NEXT edges, got {len(original_next)}')
    if set(graph.get('scene_ids', canon_ids)) != set(canon_ids):
        raise ValueError('canonical graph scene IDs do not match canonical index')
    if boundary.get('policy', {}).get('automatic_canon_mutation') is not False:
        raise ValueError('unsafe boundary input policy')
    candidates = boundary['boundary_candidates']
    alignments = boundary['alignment_reviews']
    if len(candidates) != 198 or len(alignments) != 24:
        raise ValueError('unexpected candidate/alignment count')

    nodes = []
    for s in scenes:
        nodes.append({'node_id': s['scene_id'], 'node_kind': 'CANONICAL_SCENE',
                      'episode_key': s['episode_key'], 'source_path': s['source_path'],
                      'source_line': s['source_line'], 'canonical_scene_id': s['scene_id'],
                      'review_required': False})
    for c in candidates:
        if c.get('canonical_scene_id') is not None or c.get('review_required') is not True:
            raise ValueError('candidate canon promotion or review bypass')
        nodes.append({'node_id': 'candidate:' + c['candidate_id'],
                      'node_kind': 'SCENE_CANDIDATE', 'episode_key': c['episode_key'],
                      'source_path': c['source_path'], 'source_line': c['start_line'],
                      'end_line_exclusive_proposed': c.get('end_line_exclusive_proposed'),
                      'boundary_relation': c['boundary_relation'],
                      'content_marker': c.get('content_marker'),
                      'canonical_scene_id': None, 'review_required': True})
    node_ids = [n['node_id'] for n in nodes]
    if len(node_ids) != len(set(node_ids)):
        raise ValueError('duplicate graph node IDs')
    node_set = set(node_ids)

    # Preserve original edges unchanged, including their evidence and metadata.
    edges = list(original_edges)
    # DOCUMENT_ORDER_ADJACENT is a separate, explicitly non-chronological overlay.
    grouped = {}
    for n in nodes:
        grouped.setdefault((n['episode_key'], n['source_path']), []).append(n)
    for key, group in sorted(grouped.items()):
        ordered = sorted(group, key=lambda n: (n['source_line'], n['node_id']))
        if len({n['source_line'] for n in ordered}) != len(ordered):
            raise ValueError(f'colliding source starts in {key}')
        for a, b in zip(ordered, ordered[1:]):
            if a['node_kind'] == b['node_kind'] == 'CANONICAL_SCENE':
                continue  # Existing DOCUMENT_NEXT is authoritative for canonical-only edges.
            edges.append({'edge_type': 'DOCUMENT_ORDER_ADJACENT_PROPOSED',
                          'from': a['node_id'], 'to': b['node_id'],
                          'episode_key': key[0], 'source_path': key[1],
                          'verified': False, 'review_required': True,
                          'story_chronology': False})
    for a in alignments:
        target = a.get('proposed_canonical_scene_id')
        if target not in node_set:
            raise ValueError(f'alignment target missing: {target}')
        edges.append({'edge_type': 'HEADING_ALIGNMENT_REVIEW',
                      'from': 'heading:' + a['candidate_id'], 'to': target,
                      'source_path': a['source_path'], 'heading_line': a['heading_line'],
                      'relation': a['relation'], 'verified': False,
                      'review_required': True, 'alignment_applied': False,
                      'story_chronology': False})
    if edges[:len(original_edges)] != original_edges:
        raise AssertionError('original graph edges modified')
    return {'version': '0.6-phase2', 'policy': POLICY,
            'summary': {'canonical_scenes': len(scenes), 'candidate_scenes': len(candidates),
                        'alignment_reviews': len(alignments),
                        'canonical_document_next_preserved': len(original_next),
                        'overlay_order_edges': sum(e.get('edge_type') == 'DOCUMENT_ORDER_ADJACENT_PROPOSED' for e in edges),
                        'overlay_alignment_edges': len(alignments),
                        'total_nodes': len(nodes), 'total_edges': len(edges)},
            'nodes': nodes, 'edges': edges, 'alignment_reviews': alignments}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--reports', type=Path, default=Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/reports')
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    def load(name):
        return json.loads((args.reports / name).read_text(encoding='utf-8'))
    result = build(load('canonical-scene-v044.json'), load('scene-graph-v050.json'),
                   load('scene-boundary-resolution-v060.json'))
    target = args.output or args.reports / 'unified-scene-graph-v060.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result['summary'], ensure_ascii=False, indent=2))
    print('Report:', target)

if __name__ == '__main__':
    main()
