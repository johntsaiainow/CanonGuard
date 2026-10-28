#!/usr/bin/env python3
"""V0.7 read-only, source-grounded Story Query CLI.

Text matches are not identity resolution; date mentions are not scene dates.
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

DEFAULT_ROOT = Path.home() / 'StoryArchitect-Staging/Combat-Cinderella'


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def index_scenes(graph):
    nodes = graph['nodes']
    indexed = defaultdict(list)
    seen = set()
    for n in nodes:
        if n['node_id'] in seen:
            raise ValueError('duplicate node_id: ' + n['node_id'])
        seen.add(n['node_id'])
        if n['node_kind'] not in ('CANONICAL_SCENE', 'SCENE_CANDIDATE', 'DOCUMENT_SECTION'):
            continue
        indexed[n['source_path']].append(n)
    spans = []
    for source_path, group in indexed.items():
        group.sort(key=lambda n: (n['source_line'], n['node_id']))
        if len({n['source_line'] for n in group}) != len(group):
            raise ValueError('ambiguous scene starts: ' + source_path)
        for i, n in enumerate(group):
            end = group[i + 1]['source_line'] if i + 1 < len(group) else None
            # End is a query window boundary, NOT a verified scene ending.
            spans.append((n, end))
    return spans



def structural_fallback_nodes(graph, structural):
    """Add read-only document sections only for sources with no scene nodes.

    Structural headings provide query windows, not verified scene boundaries.
    Non-story metadata headings act as boundary sentinels, not search results.
    """
    covered = {n['source_path'] for n in graph['nodes']
               if n.get('node_kind') in ('CANONICAL_SCENE', 'SCENE_CANDIDATE')}
    groups = defaultdict(list)
    for n in structural.get('nodes', []):
        source = n.get('source_path')
        line = n.get('source_line')
        if (source and source not in covered and isinstance(line, int) and line > 0):
            groups[source].append(n)
    added = []
    for source, nodes in groups.items():
        nodes.sort(key=lambda n: (n['source_line'], n.get('node_id', '')))
        # A title or section heading at L1 anchors the preamble; otherwise
        # add a document-level preamble so no content before the first heading is lost.
        if nodes[0]['source_line'] > 1:
            first = nodes[0]
            added.append({'node_id': 'fallback:' + source + ':L1',
                          'node_kind': 'DOCUMENT_SECTION',
                          'episode_key': first['episode_key'],
                          'source_path': source, 'source_line': 1,
                          'structural_type': 'DOCUMENT_PREAMBLE',
                          'heading_raw': '', 'canonical_scene_id': None,
                          'review_required': False})
        seen_lines = set()
        for n in nodes:
            line = n['source_line']
            if line in seen_lines:
                continue
            seen_lines.add(line)
            typ = n.get('node_type', 'UNKNOWN')
            added.append({'node_id': 'fallback:' + source + ':L' + str(line),
                          'node_kind': 'DOCUMENT_SECTION',
                          'episode_key': n['episode_key'],
                          'source_path': source, 'source_line': line,
                          'structural_type': typ,
                          'heading_raw': n.get('heading_raw', ''),
                          'searchable': typ not in ('METADATA', 'VERSION'),
                          'canonical_scene_id': None,
                          'review_required': False})
    return added


def read_lines(root, relative):
    base = root.resolve()
    path = (base / relative).resolve()
    if not path.is_relative_to(base):
        raise ValueError('source path escapes incoming directory: ' + relative)
    # Surrogateescape preserves undecodable bytes without silently replacing evidence.
    return path.read_bytes().decode('utf-8', errors='surrogateescape').splitlines()


def date_evidence_index(chronology):
    by_source = defaultdict(list)
    for ep in chronology.get('episodes', []):
        for e in ep.get('evidence', []):
            if e.get('type') == 'DATE':
                by_source[ep['source_path']].append(e)
    return by_source


def query(graph, incoming, *, character=None, episode=None, date=None,
          chronology=None, structural=None, include_candidates=False, limit=30, context=1):
    if not (character or episode or date):
        raise ValueError('provide --character, --episode, or --date')
    if date and chronology is None:
        raise ValueError('date query requires chronology evidence report')
    if limit < 1 or context < 0:
        raise ValueError('limit must be positive and context nonnegative')
    dates = date_evidence_index(chronology or {})
    output = []
    cache = {}
    query_graph = {'nodes': list(graph['nodes'])}
    if structural is not None:
        query_graph['nodes'].extend(structural_fallback_nodes(graph, structural))
    for node, next_start in index_scenes(query_graph):
        if node.get('searchable') is False:
            continue
        if node['node_kind'] == 'SCENE_CANDIDATE' and not include_candidates:
            continue
        if episode and node['episode_key'].casefold() != episode.casefold():
            continue
        source = node['source_path']
        if source not in cache:
            cache[source] = read_lines(incoming, source)
        lines = cache[source]
        start = node['source_line']
        if not isinstance(start, int) or start < 1 or start > len(lines):
            raise ValueError(f'invalid source line: {source}:{start}')
        end = min(next_start or len(lines) + 1, len(lines) + 1)
        if end <= start:
            raise ValueError(f'invalid query window: {source}:{start}-{end}')
        matches = []
        if character:
            needle = character.casefold()
            for line_no in range(start, end):
                if needle in lines[line_no - 1].casefold():
                    matches.append({'line': line_no, 'text': lines[line_no - 1],
                                    'match_type': 'LITERAL_TEXT'})
        date_hits = []
        if date:
            for ev in dates.get(source, []):
                line_no = ev.get('line')
                if (isinstance(line_no, int) and start <= line_no < end
                        and date.casefold() in str(ev.get('value', '')).casefold()):
                    date_hits.append({'line': line_no, 'value': ev.get('value'),
                                      'context': ev.get('context'),
                                      'verified': ev.get('verified', False),
                                      'match_type': 'DATE_MENTION_ONLY'})
        if character and not matches:
            continue
        if date and not date_hits:
            continue
        # Avoid dumping whole manuscripts: bounded evidence snippets only.
        if not character and not date:
            matches = [{'line': start, 'text': lines[start - 1],
                        'match_type': 'SCENE_START'}]
        excerpts = []
        for hit in matches[:5]:
            lo = max(start, hit['line'] - context)
            hi = min(end - 1, hit['line'] + context)
            excerpts.append({'line': hit['line'], 'match_type': hit['match_type'],
                             'excerpt': [{'line': j, 'text': lines[j - 1]}
                                         for j in range(lo, hi + 1)]})
        output.append({'node_id': node['node_id'], 'node_kind': node['node_kind'],
                       'episode_key': node['episode_key'], 'source_path': source,
                       'source_line': start, 'query_window_end_exclusive': end,
                       'query_window_end_verified': False,
                       'canonical_scene_id': node.get('canonical_scene_id'),
                       'review_required': node.get('review_required', False),
                       'structural_type': node.get('structural_type'),
                       'heading_raw': node.get('heading_raw'),
                       'text_hit_count': len(matches), 'excerpts': excerpts,
                       'date_evidence': date_hits[:10],
                       'date_is_scene_date': False})
        if len(output) >= limit:
            break
    return {'version': '0.7.1', 'policy': {'read_only': True,
            'automatic_canon_mutation': False, 'automatic_story_chronology': False,
            'literal_match_is_character_identity': False,
            'date_mention_is_scene_date': False},
            'query': {'character': character, 'episode': episode, 'date': date,
                      'include_candidates': include_candidates, 'limit': limit},
            'result_count': len(output), 'results': output}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    p.add_argument('--character')
    p.add_argument('--episode')
    p.add_argument('--date', help='Literal DATE evidence value substring, NOT scene date')
    p.add_argument('--include-candidates', action='store_true')
    p.add_argument('--evidence', action='store_true', help='Display source excerpts (on by default in JSON)')
    p.add_argument('--limit', type=int, default=30)
    p.add_argument('--context', type=int, default=1)
    args = p.parse_args()
    reports = args.root / 'reports'
    graph = load_json(reports / 'unified-scene-graph-v060.json')
    structural = load_json(reports / 'structural-index-v045.json')
    chronology = (load_json(reports / 'chronology-evidence-v041.json')
                  if args.date else None)
    result = query(graph, args.root / 'incoming', character=args.character,
                   episode=args.episode, date=args.date, chronology=chronology,
                   structural=structural,
                   include_candidates=args.include_candidates, limit=args.limit,
                   context=args.context if args.evidence else 0)
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
