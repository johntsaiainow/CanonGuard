"""CanonGuard v1.1 alpha: evidence-backed *candidate* event records.

Never infer events or mutate manuscripts. Records are supplied by a reviewer;
source hashes are computed from exact original bytes, and verification delegates
back to the existing evidence_provenance contract.
"""
import hashlib
import json
from pathlib import Path

from evidence_provenance import _safe_source, verify_evidence

KINDS = frozenset({'mention', 'assertion', 'depicted_event', 'inference'})
STATUSES = frozenset({'candidate', 'reviewed', 'rejected'})
LEGACY_SCHEMA = '1.1.0-alpha1'
STABLE_SCHEMA = '1.1.0'


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def make_evidence(incoming, source_path, source_line):
    """Create byte-exact provenance for one 1-based line in an existing source."""
    root = Path(incoming).resolve()
    target = _safe_source(root, source_path)
    if target is None:
        raise ValueError('unsafe source path')
    if type(source_line) is not int or source_line < 1:
        raise ValueError('source_line must be a positive integer')
    data = target.read_bytes()
    lines = data.splitlines()
    if source_line > len(lines):
        raise ValueError('source_line is outside source')
    return {'source_path': source_path, 'source_line': source_line,
            'source_sha256': _sha(data),
            'source_line_sha256': _sha(lines[source_line - 1])}


def candidate(incoming, *, event_id, summary, evidence, evidence_kind,
              episode_key=None, scene_node_id=None, schema_version=STABLE_SCHEMA):
    """Build a reviewer-proposed candidate; does not claim canonical truth."""
    if schema_version not in (LEGACY_SCHEMA, STABLE_SCHEMA):
        raise ValueError('unsupported candidate schema')
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError('event_id required')
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError('summary required')
    if evidence_kind not in KINDS:
        raise ValueError('unsupported evidence_kind')
    if not isinstance(evidence, dict):
        raise ValueError('evidence must be an object')
    result = verify_evidence(incoming, evidence)
    if result['status'] != 'VERIFIED':
        raise ValueError('source evidence is not verified: ' + result['status'])
    return {'schema_version': schema_version, 'event_id': event_id,
            'status': 'candidate', 'summary': summary,
            'evidence_kind': evidence_kind,
            'episode_key': episode_key, 'scene_node_id': scene_node_id,
            'participants': [], 'story_time': None,
            'story_time_verified': False, 'canon_confirmed': False,
            'evidence': [dict(evidence)]}


def validate_registry(incoming, registry):
    """Validate an untrusted registry and report verification for every anchor."""
    if not isinstance(registry, dict) or registry.get('schema_version') not in ('1.1.0-alpha1', '1.1.0'):
        raise ValueError('unsupported registry schema')
    registry_schema = registry['schema_version']
    events = registry.get('events')
    if not isinstance(events, list):
        raise ValueError('events must be an array')
    ids = set()
    results = []
    for event in events:
        if not isinstance(event, dict):
            raise ValueError('event must be an object')
        event_schema = event.get('schema_version')
        allowed = (LEGACY_SCHEMA,) if registry_schema == LEGACY_SCHEMA else (LEGACY_SCHEMA, STABLE_SCHEMA)
        if event_schema not in allowed:
            raise ValueError('unsupported or incompatible event schema')
        event_id = event.get('event_id')
        if not isinstance(event_id, str) or not event_id.strip() or event_id in ids:
            raise ValueError('missing or duplicate event_id')
        ids.add(event_id)
        if event.get('status') not in STATUSES or event.get('evidence_kind') not in KINDS:
            raise ValueError('invalid status or evidence_kind')
        if event.get('canon_confirmed') is not False:
            raise ValueError('registry cannot assert canon')
        evidence = event.get('evidence')
        if not isinstance(evidence, list) or not evidence:
            raise ValueError('event requires evidence')
        checks = [verify_evidence(incoming, anchor) for anchor in evidence]
        results.append({'event_id': event_id, 'evidence_statuses':
                        [check['status'] for check in checks],
                        'verified': all(check['status'] == 'VERIFIED' for check in checks)})
    return {'schema_version': STABLE_SCHEMA, 'event_count': len(results),
            'all_verified': all(r['verified'] for r in results), 'results': results}


def new_registry(events=(), *, schema_version=STABLE_SCHEMA):
    if schema_version not in (LEGACY_SCHEMA, STABLE_SCHEMA):
        raise ValueError('unsupported registry schema')
    return {'schema_version': schema_version, 'policy': {
        'read_only_manuscripts': True, 'automatic_canon_mutation': False,
        'event_candidate_is_canon': False}, 'events': list(events)}
