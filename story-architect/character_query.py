#!/usr/bin/env python3
"""V0.8 read-only curated character alias search over Story Query V0.7.1.

No identity inference, no automatic canon updates, no chronology promotion.
"""
import argparse
import json
import inspect
import re
from pathlib import Path

import story_query

REGISTRY_FILE = Path(__file__).with_name('character_registry.json')


def load_registry(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    chars = data['characters']
    ids = set()
    alias_owner = {}
    for char in chars:
        cid = char['character_id']
        if cid in ids:
            raise ValueError(f'duplicate character_id: {cid}')
        ids.add(cid)
        if not char.get('canonical_name') or not char.get('aliases'):
            raise ValueError(f'incomplete character: {cid}')
        for alias in char['aliases']:
            if not alias or not alias.strip():
                raise ValueError(f'empty alias: {cid}')
            key = alias.casefold()
            if key in alias_owner and alias_owner[key] != cid:
                raise ValueError(f'ambiguous alias: {alias}')
            alias_owner[key] = cid
    return chars


def resolve_character(chars, name):
    name = name.casefold()
    hits = [c for c in chars if name == c['character_id'].casefold()
            or name == c['canonical_name'].casefold()
            or any(name == a.casefold() for a in c['aliases'])]
    if len(hits) != 1:
        raise ValueError('unknown or ambiguous character: ' + name)
    return hits[0]


def alias_pattern(alias):
    """Unicode-aware token boundaries for Latin aliases; literal for CJK."""
    escaped = re.escape(alias)
    left = r'(?<!\w)' if alias[0].isascii() and (alias[0].isalnum() or alias[0] == '_') else ''
    right = r'(?!\w)' if alias[-1].isascii() and (alias[-1].isalnum() or alias[-1] == '_') else ''
    return re.compile(left + escaped + right, re.IGNORECASE)


def search(graph, incoming, registry, *, character, episode=None,
           include_candidates=False, limit=30, context=1, structural=None):
    if limit < 1 or context < 0:
        raise ValueError('limit must be positive and context nonnegative')
    chars = load_registry(registry)
    char = resolve_character(chars, character)
    aliases = list(dict.fromkeys(char['aliases']))
    patterns = [(alias, alias_pattern(alias)) for alias in aliases]
    # Query all episode windows without truncation; the V0.7.1 query API
    # requires an episode, character, or date filter.
    episode_keys = ([episode] if episode else sorted(
        {n['episode_key'] for n in graph['nodes'] if n.get('episode_key')}
        | {n['episode_key'] for n in (structural or {}).get('nodes', [])
           if n.get('episode_key')}))
    signature = inspect.signature(story_query.query)
    structural_kw = {}
    for key in ('structural', 'structural_index', 'structure'):
        if key in signature.parameters:
            structural_kw[key] = structural
            break
    base_results = []
    for episode_key in episode_keys:
        response = story_query.query(
            graph, incoming, episode=episode_key, character=None, date=None,
            include_candidates=include_candidates, limit=10**9, context=0,
            **structural_kw)
        base_results.extend(response['results'])
    results = []
    cache = {}
    for section in base_results:
        source = section['source_path']
        if source not in cache:
            cache[source] = story_query.read_lines(incoming, source)
        lines = cache[source]
        start = section['source_line']
        end = section['query_window_end_exclusive']
        hits = []
        for line_no in range(start, end):
            line = lines[line_no - 1]
            matching = [alias for alias, pattern in patterns if pattern.search(line)]
            if matching:
                lo = max(start, line_no - context)
                hi = min(end - 1, line_no + context)
                hits.append({
                    'line': line_no, 'matched_aliases': matching,
                    'match_type': 'CURATED_ALIAS_TEXT',
                    'excerpt': [{'line': j, 'text': lines[j - 1]}
                                for j in range(lo, hi + 1)]})
        if not hits:
            continue
        item = dict(section)
        item['character_id'] = char['character_id']
        item['canonical_name'] = char['canonical_name']
        item['text_hit_count'] = len(hits)
        item['excerpts'] = hits[:5]
        item['identity_resolution'] = 'CURATED_ALIAS_MATCH'
        item['identity_verified_in_context'] = False
        results.append(item)
        if len(results) >= limit:
            break
    return {
        'version': '0.8',
        'policy': {'read_only': True, 'curated_aliases_only': True,
                   'automatic_canon_mutation': False,
                   'automatic_story_chronology': False,
                   'alias_match_proves_contextual_identity': False},
        'query': {'character': character, 'character_id': char['character_id'],
                  'episode': episode, 'include_candidates': include_candidates,
                  'limit': limit},
        'result_count': len(results), 'results': results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=story_query.DEFAULT_ROOT)
    p.add_argument('--registry', type=Path, default=REGISTRY_FILE)
    p.add_argument('--character', required=True)
    p.add_argument('--episode')
    p.add_argument('--include-candidates', action='store_true')
    p.add_argument('--limit', type=int, default=30)
    p.add_argument('--context', type=int, default=1)
    args = p.parse_args()
    reports = args.root / 'reports'
    graph = story_query.load_json(reports / 'unified-scene-graph-v060.json')
    structural = story_query.load_json(reports / 'structural-index-v045.json')
    result = search(graph, args.root / 'incoming', args.registry,
                    character=args.character, episode=args.episode,
                    include_candidates=args.include_candidates,
                    limit=args.limit, context=args.context,
                    structural=structural)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
