"""V1.0 RC1 Phase 2 schema adapters; evidence annotations, never canon assertions."""

SECTION_TYPES = {'PROLOGUE', 'CHAPTER', 'EPILOGUE', 'ACT', 'SEGMENT', 'SECTION', 'SCENE_HEADING', 'SLUGLINE'}


def _nodes(index):
    return index.get('nodes', []) if isinstance(index, dict) else []


def _line(node):
    value = node.get('source_line')
    return value if type(value) is int and value > 0 else None


def annotate(*, relative, episode, number, content, character=None, registry=None,
             structural=None, scene_graph=None, chronology=None):
    """Attach provenance-aware labels without asserting identity, time, or scene containment."""
    characters = registry.get('characters', []) if isinstance(registry, dict) else []
    character_info = None
    if character is not None:
        hits = []
        for record in characters:
            if not isinstance(record, dict):
                continue
            aliases = list(dict.fromkeys([record.get('canonical_name', '')] + record.get('aliases', [])))
            aliases = [a for a in aliases if isinstance(a, str) and a]
            if any(a.casefold() == character.casefold() for a in aliases + [record.get('character_id', '')]):
                hits.append((record, [a for a in aliases if a.casefold() in content.casefold()]))
        if len(hits) == 1:
            record, matches = hits[0]
            character_info = {'character_id': record.get('character_id'),
                              'canonical_name': record.get('canonical_name'),
                              'matched_aliases': matches, 'identity_verified': False,
                              'match_method': 'REGISTRY_LITERAL_ALIAS'}
    sections = sorted((n for n in _nodes(structural) if isinstance(n, dict)
                       and n.get('episode_key') == episode and n.get('source_path') == relative
                       and n.get('node_type') in SECTION_TYPES and _line(n)), key=_line)
    preceding = [n for n in sections if _line(n) <= number]
    section = preceding[-1] if preceding else None
    next_start = next((_line(n) for n in sections if _line(n) > number), None)
    structure = ({'node_id': section.get('node_id'), 'node_type': section.get('node_type'),
                  'heading_raw': section.get('heading_raw'), 'source_line': _line(section),
                  'range_end_exclusive': next_start,
                  'relation': 'DOCUMENT_HEADING_INTERVAL_UNVERIFIED'} if section else None)
    scenes = sorted((n for n in _nodes(scene_graph) if isinstance(n, dict)
                     and n.get('episode_key') == episode and n.get('source_path') == relative
                     and n.get('node_kind') == 'CANONICAL_SCENE' and _line(n)), key=_line)
    prior_scenes = [n for n in scenes if _line(n) <= number]
    scene = ({'status': 'NEAREST_PRECEDING_UNVERIFIED', 'node_id': prior_scenes[-1].get('node_id'),
              'source_line': _line(prior_scenes[-1]), 'containment_verified': False}
             if prior_scenes else {'status': 'NO_SCENE_NODE' if not scenes else 'BEFORE_FIRST_SCENE'})
    same_line = []
    references = []
    story_date_status = 'unverified'
    if isinstance(chronology, dict):
        for entry in chronology.get('episodes', []):
            if not isinstance(entry, dict) or entry.get('episode_key') != episode or entry.get('source_path') not in (None, relative):
                continue
            story_date_status = entry.get('story_date_status') or 'unverified'
            for evidence in entry.get('evidence', []):
                if not isinstance(evidence, dict):
                    continue
                record = {'type': evidence.get('type'), 'value': evidence.get('value'),
                          'line': evidence.get('line'), 'column': evidence.get('column'),
                          'context_type': evidence.get('context_type'), 'verified': evidence.get('verified') is True}
                if evidence.get('line') == number:
                    same_line.append(record)
                if evidence.get('type') == 'DATE':
                    references.append(record)
    return {'character': character_info, 'structure': structure, 'scene': scene,
            'chronology': {'story_date_status': story_date_status,
                           'same_line_evidence': same_line,
                           'document_date_reference_count': len(references),
                           'document_date_references': references,
                           'date_attribution_verified': False}}
