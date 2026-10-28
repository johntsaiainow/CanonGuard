"""Reviewer-authored, evidence-backed links between events in different episodes.

A verified hash proves only source provenance, never event identity, a
contradiction, or canonical truth. No similarity matching or auto-merge.
"""
from copy import deepcopy
from event_evidence import validate_registry
from evidence_provenance import verify_evidence

SCHEMA = '1.1.0-alpha4'
RELATIONS = frozenset({'SAME_EVENT_CANDIDATE', 'RELATED_EVENT',
                       'CONTRADICTORY_ACCOUNT'})


def new_graph(links=(), *, schema_version='1.1.0'):
    if schema_version not in (SCHEMA, '1.1.0'):
        raise ValueError('unsupported graph schema')
    return {'schema_version': schema_version,
            'policy': {'read_only_manuscripts': True,
                       'automatic_canon_mutation': False,
                       'text_similarity_proves_identity': False,
                       'verified_evidence_is_canon': False,
                       'automatic_event_merge': False},
            'links': deepcopy(list(links))}


def make_link(*, link_id, left_event_id, right_event_id, relation,
              left_evidence, right_evidence, review_note=None):
    """Propose a cross-episode relationship with one anchor per event."""
    for name, value in (('link_id', link_id), ('left_event_id', left_event_id),
                        ('right_event_id', right_event_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + ' must be a nonempty string')
    if left_event_id == right_event_id:
        raise ValueError('self links are not supported')
    if relation not in RELATIONS:
        raise ValueError('invalid cross-episode relation')
    if not isinstance(left_evidence, dict) or not isinstance(right_evidence, dict):
        raise ValueError('both evidence anchors must be objects')
    if review_note is not None and not isinstance(review_note, str):
        raise ValueError('review_note must be text or null')
    return {'link_id': link_id, 'left_event_id': left_event_id,
            'right_event_id': right_event_id, 'relation': relation,
            'left_evidence': deepcopy(left_evidence),
            'right_evidence': deepcopy(right_evidence),
            'review_note': review_note, 'status': 'candidate',
            'canon_confirmed': False, 'identity_confirmed': False,
            'merge_performed': False}


def validate_graph(incoming, graph, event_registry):
    """Validate link structure, event membership, and both source anchors.

    Stale evidence is reported, not silently dropped. Diagnostics are review
    prompts, not verdicts about the manuscript or its canon.
    """
    if not isinstance(graph, dict) or graph.get('schema_version') not in (SCHEMA, '1.1.0'):
        raise ValueError('unsupported cross-episode graph schema')
    links = graph.get('links')
    if not isinstance(links, list):
        raise ValueError('links must be an array')
    event_report = validate_registry(incoming, event_registry)
    events = {event['event_id']: event for event in event_registry['events']}
    seen = set()
    results = []
    pair_relations = {}
    for link in links:
        if not isinstance(link, dict):
            raise ValueError('link must be an object')
        lid = link.get('link_id')
        if not isinstance(lid, str) or not lid.strip() or lid in seen:
            raise ValueError('missing or duplicate link_id')
        seen.add(lid)
        left_id, right_id = link.get('left_event_id'), link.get('right_event_id')
        if (not isinstance(left_id, str) or not isinstance(right_id, str)
                or left_id not in events or right_id not in events):
            raise ValueError('unknown event id')
        if left_id == right_id:
            raise ValueError('self links are not supported')
        left, right = events[left_id], events[right_id]
        ep_left, ep_right = left.get('episode_key'), right.get('episode_key')
        if (not isinstance(ep_left, str) or not ep_left.strip()
                or not isinstance(ep_right, str) or not ep_right.strip()):
            raise ValueError('both events require explicit episode_key')
        if ep_left == ep_right:
            raise ValueError('cross-episode links require distinct episode keys')
        relation = link.get('relation')
        if relation not in RELATIONS:
            raise ValueError('invalid relation')
        if (link.get('status') != 'candidate'
                or link.get('canon_confirmed') is not False
                or link.get('identity_confirmed') is not False
                or link.get('merge_performed') is not False):
            raise ValueError('links cannot assert canon, identity or merge')
        anchors = []
        for side, event in (('left_evidence', left), ('right_evidence', right)):
            anchor = link.get(side)
            if not isinstance(anchor, dict) or anchor not in event['evidence']:
                raise ValueError(side + ' must match its event evidence')
            anchors.append(anchor)
        statuses = [verify_evidence(incoming, anchor)['status'] for anchor in anchors]
        verified = all(status == 'VERIFIED' for status in statuses)
        results.append({'link_id': lid, 'left_event_id': left_id,
                        'right_event_id': right_id,
                        'left_episode_key': ep_left, 'right_episode_key': ep_right,
                        'relation': relation, 'left_evidence_status': statuses[0],
                        'right_evidence_status': statuses[1], 'verified': verified,
                        'status': 'candidate', 'canon_confirmed': False,
                        'identity_confirmed': False, 'merge_performed': False})
        if verified:
            pair = tuple(sorted((left_id, right_id)))
            pair_relations.setdefault(pair, set()).add(relation)
    diagnostics = []
    for pair, relations in sorted(pair_relations.items()):
        if len(relations) > 1:
            diagnostics.append({'type': 'MULTIPLE_RELATION_CANDIDATES',
                                'event_ids': list(pair),
                                'relations': sorted(relations)})
    return {'schema_version': '1.1.0', 'link_count': len(results),
            'event_evidence_all_verified': event_report['all_verified'],
            'all_verified': event_report['all_verified'] and all(r['verified'] for r in results),
            'review_required': bool(diagnostics), 'diagnostics': diagnostics,
            'results': results}


def query(report, *, event_id=None, episode_key=None, relation=None):
    if relation is not None and relation not in RELATIONS:
        raise ValueError('invalid relation filter')
    if event_id is not None and (not isinstance(event_id, str) or not event_id.strip()):
        raise ValueError('invalid event_id filter')
    if episode_key is not None and (not isinstance(episode_key, str) or not episode_key.strip()):
        raise ValueError('invalid episode_key filter')
    rows = [deepcopy(row) for row in report['results']
            if (event_id is None or event_id in (row['left_event_id'], row['right_event_id']))
            and (episode_key is None or episode_key in
                 (row['left_episode_key'], row['right_episode_key']))
            and (relation is None or row['relation'] == relation)]
    return {'result_count': len(rows), 'results': rows}
