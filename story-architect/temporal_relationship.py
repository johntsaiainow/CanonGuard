"""Evidence-backed, reviewer-authored temporal relations between candidate events.

Document order, scene order, and narrative chronology are never treated as
story-time facts. Verification proves source bytes, not temporal truth.
"""
from copy import deepcopy
from event_evidence import validate_registry
from evidence_provenance import verify_evidence

SCHEMA = '1.1.0-alpha3'
RELATIONS = frozenset({'BEFORE', 'AFTER', 'OVERLAPS', 'UNKNOWN'})


def new_graph(links=(), *, schema_version='1.1.0'):
    if schema_version not in (SCHEMA, '1.1.0'):
        raise ValueError('unsupported graph schema')
    return {'schema_version': schema_version, 'policy': {
        'read_only_manuscripts': True, 'automatic_canon_mutation': False,
        'document_order_is_story_time': False, 'verified_evidence_is_canon': False,
        'transitive_inference_is_canon': False}, 'links': deepcopy(list(links))}


def make_link(*, link_id, left_event_id, right_event_id, relation, evidence,
              review_note=None):
    """Create an unconfirmed temporal claim with an event-associated anchor."""
    for name, value in (('link_id', link_id), ('left_event_id', left_event_id),
                        ('right_event_id', right_event_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(name + ' must be a nonempty string')
    if left_event_id == right_event_id:
        raise ValueError('self relation is not supported')
    if relation not in RELATIONS:
        raise ValueError('invalid temporal relation')
    if not isinstance(evidence, dict):
        raise ValueError('evidence must be an object')
    if review_note is not None and not isinstance(review_note, str):
        raise ValueError('review_note must be text or null')
    return {'link_id': link_id, 'left_event_id': left_event_id,
            'right_event_id': right_event_id, 'relation': relation,
            'status': 'candidate', 'canon_confirmed': False,
            'review_note': review_note, 'evidence': deepcopy(evidence)}


def _cycles(edges):
    """Return deterministic strongly connected cyclic groups, not inferred facts."""
    nodes = sorted({n for edge in edges for n in edge})
    adjacency = {n: set() for n in nodes}
    for left, right in edges:
        adjacency[left].add(right)
    index = 0
    stack = []
    on_stack = set()
    indices = {}
    low = {}
    components = []

    def visit(node):
        nonlocal index
        indices[node] = low[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for nxt in sorted(adjacency[node]):
            if nxt not in indices:
                visit(nxt)
                low[node] = min(low[node], low[nxt])
            elif nxt in on_stack:
                low[node] = min(low[node], indices[nxt])
        if low[node] == indices[node]:
            component = []
            while True:
                item = stack.pop()
                on_stack.remove(item)
                component.append(item)
                if item == node:
                    break
            if len(component) > 1:
                components.append(sorted(component))

    for node in nodes:
        if node not in indices:
            visit(node)
    return sorted(components)


def validate_graph(incoming, graph, event_registry):
    """Validate links, verify anchors, and flag candidate ordering conflicts.

    Conflicts are diagnostics, not verdicts. Stale evidence is excluded from
    ordering analysis but is still reported as unverified.
    """
    if not isinstance(graph, dict) or graph.get('schema_version') not in (SCHEMA, '1.1.0'):
        raise ValueError('unsupported temporal graph schema')
    links = graph.get('links')
    if not isinstance(links, list):
        raise ValueError('links must be an array')
    event_report = validate_registry(incoming, event_registry)
    events = {e['event_id']: e for e in event_registry['events']}
    seen = set()
    rows = []
    edges = []
    overlap_pairs = set()
    unknown_pairs = set()
    for link in links:
        if not isinstance(link, dict):
            raise ValueError('link must be an object')
        lid = link.get('link_id')
        if not isinstance(lid, str) or not lid.strip() or lid in seen:
            raise ValueError('missing or duplicate link_id')
        seen.add(lid)
        left, right = link.get('left_event_id'), link.get('right_event_id')
        if not isinstance(left, str) or not isinstance(right, str) or left not in events or right not in events:
            raise ValueError('unknown event id')
        if left == right:
            raise ValueError('self relation is not supported')
        relation = link.get('relation')
        if relation not in RELATIONS:
            raise ValueError('invalid temporal relation')
        if link.get('status') != 'candidate' or link.get('canon_confirmed') is not False:
            raise ValueError('temporal links must remain noncanonical candidates')
        anchor = link.get('evidence')
        if not isinstance(anchor, dict) or (anchor not in events[left]['evidence'] and
                                            anchor not in events[right]['evidence']):
            raise ValueError('anchor must belong to a referenced event')
        check = verify_evidence(incoming, anchor)
        verified = check['status'] == 'VERIFIED'
        rows.append({'link_id': lid, 'left_event_id': left, 'right_event_id': right,
                     'relation': relation, 'evidence_status': check['status'],
                     'verified': verified, 'canon_confirmed': False})
        if verified:
            pair = frozenset((left, right))
            if relation == 'BEFORE':
                edges.append((left, right))
            elif relation == 'AFTER':
                edges.append((right, left))
            elif relation == 'OVERLAPS':
                overlap_pairs.add(pair)
            else:
                unknown_pairs.add(pair)
    cycles = _cycles(edges)
    # Explicit opposing relations are contradictory candidates; UNKNOWN is an
    # absence of an assertion, not a conflict with other assertions.
    order_pairs = {frozenset(edge) for edge in edges}
    overlap_order = sorted([sorted(pair) for pair in overlap_pairs & order_pairs])
    diagnostics = []
    for group in cycles:
        diagnostics.append({'type': 'ORDER_CYCLE', 'event_ids': group})
    for pair in overlap_order:
        diagnostics.append({'type': 'ORDER_OVERLAP_CONFLICT', 'event_ids': pair})
    return {'schema_version': '1.1.0', 'link_count': len(rows),
            'event_evidence_all_verified': event_report['all_verified'],
            'all_verified': event_report['all_verified'] and all(r['verified'] for r in rows),
            'review_required': bool(diagnostics), 'diagnostics': diagnostics,
            'results': rows}


def query(report, *, event_id=None, relation=None):
    if relation is not None and relation not in RELATIONS:
        raise ValueError('invalid relation filter')
    rows = [deepcopy(row) for row in report['results']
            if (event_id is None or event_id in (row['left_event_id'], row['right_event_id']))
            and (relation is None or row['relation'] == relation)]
    return {'result_count': len(rows), 'results': rows}
