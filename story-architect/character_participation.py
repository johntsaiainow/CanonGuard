"""Evidence-backed, reviewer-authored character/event relationships.

Verification establishes byte provenance, never narrative truth or canon.
"""
from copy import deepcopy
from event_evidence import validate_registry
from evidence_provenance import verify_evidence

SCHEMA = '1.1.0-alpha2'
RELATIONS = frozenset({'mentioned', 'speaker', 'witness', 'participant', 'inferred'})


def new_graph(links=(), *, schema_version='1.1.0'):
    if schema_version not in (SCHEMA, '1.1.0'):
        raise ValueError('unsupported graph schema')
    return {'schema_version': schema_version, 'policy': {
        'read_only_manuscripts': True, 'automatic_canon_mutation': False,
        'verified_evidence_is_canon': False}, 'links': deepcopy(list(links))}


def make_link(*, link_id, event_id, character_id, relation, evidence,
              review_note=None):
    """Create a proposed relation. Evidence must be an existing event anchor."""
    for name, value in [('link_id', link_id), ('event_id', event_id),
                        ('character_id', character_id)]:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + ' must be a nonempty string')
    if relation not in RELATIONS:
        raise ValueError('invalid relation')
    if not isinstance(evidence, dict):
        raise ValueError('evidence must be an object')
    if review_note is not None and not isinstance(review_note, str):
        raise ValueError('review_note must be text or null')
    return {'link_id': link_id, 'event_id': event_id,
            'character_id': character_id, 'relation': relation,
            'status': 'candidate', 'canon_confirmed': False,
            'review_note': review_note, 'evidence': deepcopy(evidence)}


def validate_graph(incoming, graph, event_registry, characters):
    """Reject malformed graph; return per-link provenance without canon promotion.

    `characters` is the list returned by character_query.load_registry().
    """
    if not isinstance(graph, dict) or graph.get('schema_version') not in (SCHEMA, '1.1.0'):
        raise ValueError('unsupported participation graph schema')
    links = graph.get('links')
    if not isinstance(links, list):
        raise ValueError('links must be an array')
    if not isinstance(characters, list):
        raise ValueError('characters must be a registry list')
    character_ids = set()
    for character in characters:
        if not isinstance(character, dict):
            raise ValueError('invalid character record')
        cid = character.get('character_id')
        if not isinstance(cid, str) or not cid.strip() or cid in character_ids:
            raise ValueError('missing or duplicate character_id')
        character_ids.add(cid)
    event_validation = validate_registry(incoming, event_registry)
    events = {event['event_id']: event for event in event_registry['events']}
    ids = set()
    results = []
    for link in links:
        if not isinstance(link, dict):
            raise ValueError('link must be an object')
        lid = link.get('link_id')
        if not isinstance(lid, str) or not lid.strip() or lid in ids:
            raise ValueError('missing or duplicate link_id')
        ids.add(lid)
        event_id = link.get('event_id')
        character_id = link.get('character_id')
        if not isinstance(event_id, str) or event_id not in events:
            raise ValueError('unknown event_id')
        if not isinstance(character_id, str) or character_id not in character_ids:
            raise ValueError('unknown character_id')
        if link.get('relation') not in RELATIONS:
            raise ValueError('invalid relation')
        if link.get('status') != 'candidate' or link.get('canon_confirmed') is not False:
            raise ValueError('alpha2 links must remain noncanonical candidates')
        anchor = link.get('evidence')
        if not isinstance(anchor, dict) or anchor not in events[event_id]['evidence']:
            raise ValueError('link evidence must match an event evidence anchor')
        verification = verify_evidence(incoming, anchor)
        results.append({'link_id': lid, 'event_id': event_id,
                        'character_id': character_id, 'relation': link['relation'],
                        'evidence_status': verification['status'],
                        'verified': verification['status'] == 'VERIFIED',
                        'canon_confirmed': False})
    return {'schema_version': '1.1.0', 'link_count': len(results),
            'event_evidence_all_verified': event_validation['all_verified'],
            'all_verified': event_validation['all_verified'] and all(x['verified'] for x in results),
            'results': results}


def query(graph_report, *, character_id=None, event_id=None, relation=None):
    """Filter validated report; does not claim semantic participation."""
    if relation is not None and relation not in RELATIONS:
        raise ValueError('invalid relation filter')
    results = [deepcopy(row) for row in graph_report['results']
               if (character_id is None or row['character_id'] == character_id)
               and (event_id is None or row['event_id'] == event_id)
               and (relation is None or row['relation'] == relation)]
    return {'result_count': len(results), 'results': results}
