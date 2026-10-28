#!/usr/bin/env python3
"""CanonGuard V1.0 RC1 Phase 2: read-only narrative evidence federation.

Literal manuscript matches with optional registry, structural, scene and chronology
annotations. Index annotations are positional, never proof of canon or story time.
"""
import argparse
import json
import re
from pathlib import Path
from source_integrity import load_source
from narrative_schema_adapter import annotate

EPISODE = re.compile(r'(?<![A-Za-z0-9])S(\d{1,2})E(\d{1,3})(?!\d)', re.I)


def episode_key(path):
    match = EPISODE.search(Path(path).name)
    if not match:
        return None
    return f'S{int(match.group(1)):02d}E{int(match.group(2)):02d}'


def registry_aliases(registry, character):
    if not character:
        return []
    if registry is None:
        raise ValueError('character lookup requires --registry; no implicit alias inference')
    records = registry.get('characters') if isinstance(registry, dict) else registry
    if isinstance(records, dict):
        records = list(records.values())
    if not isinstance(records, list):
        raise ValueError('unsupported character registry schema')
    found = []
    for record in records:
        if not isinstance(record, dict):
            continue
        names = [record.get(k) for k in ('id', 'character_id', 'name', 'canonical_name', 'display_name')]
        aliases = record.get('aliases', [])
        if isinstance(aliases, dict):
            aliases = list(aliases.values())
        if not isinstance(aliases, list):
            raise ValueError('unsupported aliases schema')
        values = [v for v in names + aliases if isinstance(v, str) and v]
        if any(v.casefold() == character.casefold() for v in values):
            found.append(values)
    if len(found) != 1:
        raise ValueError(f'character lookup matched {len(found)} registry records; require exactly one')
    return list(dict.fromkeys(found[0]))


def _nodes(document, name):
    if document is None:
        return []
    nodes = document.get('nodes') if isinstance(document, dict) else None
    if not isinstance(nodes, list):
        raise ValueError(f'{name} requires a nodes list')
    return nodes


def _path_match(node, relative):
    return node.get('source_path') == relative


def _location(node):
    value = node.get('source_line', node.get('start_line'))
    return value if type(value) is int and value > 0 else None


def query(incoming, *, text=None, character=None, registry=None, episode=None,
          structural=None, scene_graph=None, chronology=None, limit=100):
    if not text and not character:
        raise ValueError('specify --text or --character')
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError('limit must be 1..1000')
    if episode and not re.fullmatch(r'S\d{2}E\d{2,3}', episode, re.I):
        raise ValueError('episode must be SxxExx or SxxExxx')
    aliases = registry_aliases(registry, character)
    root = Path(incoming).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('incoming must be a directory')
    structure_nodes = _nodes(structural, 'structural index')
    graph_nodes = _nodes(scene_graph, 'scene graph')
    evidence_by_episode = {}
    if chronology is not None:
        if not isinstance(chronology.get('episodes'), list):
            raise ValueError('chronology requires episodes list')
        for entry in chronology['episodes']:
            if isinstance(entry, dict):
                evidence_by_episode.setdefault(entry.get('episode_key'), []).append(entry)
    results = []
    total = 0
    scanned = 0
    for file in sorted(root.rglob('*.md')):
        if file.is_symlink() or not file.is_file() or not file.resolve().is_relative_to(root):
            continue
        rel = file.relative_to(root).as_posix()
        key = episode_key(rel)
        if episode and key != episode.upper():
            continue
        scanned += 1
        source = load_source(file)
        s_nodes = sorted((n for n in structure_nodes if isinstance(n, dict) and _path_match(n, rel) and _location(n)), key=_location)
        g_nodes = sorted((n for n in graph_nodes if isinstance(n, dict) and _path_match(n, rel) and _location(n)), key=_location)
        for line in source['lines']:
            content = line['text']
            if text and text.casefold() not in content.casefold():
                continue
            matched_aliases = [a for a in aliases if a.casefold() in content.casefold()]
            if character and not matched_aliases:
                continue
            total += 1
            if len(results) >= limit:
                continue
            number = line['number']
            preceding = [n for n in s_nodes if _location(n) <= number]
            # This is only a nearest preceding structural marker, not verified containment.
            marker = preceding[-1] if preceding else None
            scenes = [n for n in g_nodes if _location(n) <= number]
            scene = scenes[-1] if scenes else None
            time_evidence = []
            for entry in evidence_by_episode.get(key, []):
                if entry.get('source_path') not in (None, rel):
                    continue
                for item in entry.get('evidence', []):
                    if item.get('line') == number:
                        time_evidence.append({'type': item.get('type'), 'value': item.get('value'),
                                              'verified': item.get('verified') is True,
                                              'context_type': item.get('context_type')})
            adapted = annotate(relative=rel, episode=key, number=number, content=content,
                               character=character, registry=registry, structural=structural,
                               scene_graph=scene_graph, chronology=chronology)
            results.append({'character': adapted['character'], 'structure': adapted['structure'],
                            'scene': adapted['scene'], 'chronology': adapted['chronology'],
                            'episode_key': key, 'source_path': rel, 'source_line': number,
                            'source_text': content, 'source_sha256': source['source_sha256'],
                            'source_line_sha256': line['raw_sha256'],
                            'encoding_valid': line['encoding_valid'],
                            'matched_aliases': matched_aliases,
                            'character_identity_verified': False if character else None,
                            'structural_marker': ({'node_id': marker.get('node_id'),
                                                   'type': marker.get('node_type', marker.get('structural_type')),
                                                   'source_line': _location(marker),
                                                   'relation': 'NEAREST_PRECEDING_UNVERIFIED'} if marker else None),
                            'scene_marker': ({'node_id': scene.get('node_id'),
                                              'node_kind': scene.get('node_kind'),
                                              'source_line': _location(scene),
                                              'relation': 'NEAREST_PRECEDING_UNVERIFIED'} if scene else None),
                            'chronology_evidence_same_line': time_evidence})
    return {'version': '1.0-rc1-phase2', 'read_only': True,
            'query': {'text': text, 'character': character, 'episode': episode},
            'scanned_files': scanned, 'matched_lines': total,
            'returned_lines': len(results), 'truncated': total > limit,
            'results': results, 'canon_conflict_verified': False,
            'story_order_verified': False,
            'limitations': ['literal_matching_only', 'aliases_do_not_verify_character_identity',
                            'nearest_preceding_markers_do_not_verify_containment',
                            'chronology_evidence_does_not_verify_story_date',
                            'no_canon_promotion', 'no_mutation']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    parser.add_argument('--text')
    parser.add_argument('--character')
    parser.add_argument('--episode')
    parser.add_argument('--registry', type=Path)
    parser.add_argument('--structural-index', type=Path)
    parser.add_argument('--scene-graph', type=Path)
    parser.add_argument('--chronology', type=Path)
    parser.add_argument('--limit', type=int, default=100)
    args = parser.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding='utf-8')) if path else None
    result = query(args.incoming, text=args.text, character=args.character,
                   registry=read(args.registry), episode=args.episode,
                   structural=read(args.structural_index), scene_graph=read(args.scene_graph),
                   chronology=read(args.chronology), limit=args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
