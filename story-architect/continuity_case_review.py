#!/usr/bin/env python3
"""CanonGuard V0.9.7: explicit human review ledger; never writes manuscripts/canon.

Commands: init, transition, show. The review ledger is separate from the
immutable V0.9.5 evidence snapshot. Every transition requires a human actor
and a note. RESOLVED requires an explicit disposition and verified provenance.
"""
import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from evidence_provenance import verify_report

STATES = ('OPEN', 'UNDER_REVIEW', 'DEFERRED', 'RESOLVED')
TRANSITIONS = {
    'OPEN': {'UNDER_REVIEW', 'DEFERRED'},
    'UNDER_REVIEW': {'OPEN', 'DEFERRED', 'RESOLVED'},
    'DEFERRED': {'OPEN', 'UNDER_REVIEW'},
    'RESOLVED': {'UNDER_REVIEW'},
}
DISPOSITIONS = ('MANUSCRIPT_REVISION_NEEDED', 'ACCEPTED_AS_INTENTIONAL',
                'NO_CONFLICT', 'SUPERSEDED_DRAFT')


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _read_json(path):
    with Path(path).open('rb') as stream:
        return json.load(stream)


def _atomic_new(path, data):
    """Exclusive creation, never overwrite an existing ledger."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _save(path, data):
    """Atomic replacement; caller must hold the ledger lock."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('ledger must be a regular file, not a symlink')
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    fd, tmp = tempfile.mkstemp(prefix='.review-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _load_snapshot(path):
    raw = Path(path).read_bytes()
    snapshot = json.loads(raw)
    if snapshot.get('version') != '0.9.5' or not isinstance(snapshot.get('cases'), list):
        raise ValueError('expected V0.9.5 snapshot with cases')
    ids = [c.get('case_id') for c in snapshot['cases']]
    if not ids or any(not isinstance(x, str) or not x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError('snapshot requires unique, nonempty case IDs')
    return snapshot, _digest(raw)


def initialize(snapshot_path, ledger_path):
    snapshot, sha = _load_snapshot(snapshot_path)
    ledger = {'version': '0.9.7', 'read_only_manuscripts': True,
              'automatic_canon_mutation': False,
              'snapshot_path': str(Path(snapshot_path).resolve()),
              'snapshot_sha256': sha, 'revision': 0,
              'cases': {c['case_id']: {'status': 'OPEN', 'disposition': None,
                                      'events': []} for c in snapshot['cases']}}
    _atomic_new(ledger_path, ledger)
    return ledger


def _validate_snapshot(ledger):
    snapshot, sha = _load_snapshot(ledger['snapshot_path'])
    if sha != ledger['snapshot_sha256']:
        raise ValueError('snapshot changed since ledger initialization')
    if set(ledger['cases']) != {c['case_id'] for c in snapshot['cases']}:
        raise ValueError('ledger cases do not match snapshot')
    return snapshot


def _update(ledger, case_id, state, actor, note, disposition, incoming, now):
    if state not in STATES:
        raise ValueError('invalid target state')
    if not actor or not actor.strip() or not note or not note.strip():
        raise ValueError('actor and review note are required')
    if case_id not in ledger['cases']:
        raise ValueError('unknown case ID')
    case = ledger['cases'][case_id]
    if state not in TRANSITIONS[case['status']]:
        raise ValueError(f'invalid transition {case["status"]} -> {state}')
    if state == 'RESOLVED':
        if disposition not in DISPOSITIONS:
            raise ValueError('RESOLVED requires an explicit disposition')
        snapshot = _validate_snapshot(ledger)
        case_data = next(c for c in snapshot['cases'] if c['case_id'] == case_id)
        result = verify_report(incoming, {'version': '0.9.5', 'cases': [case_data]})
        if not result['all_verified']:
            raise ValueError('cannot resolve: evidence provenance is not fully VERIFIED')
    elif disposition is not None:
        raise ValueError('disposition only allowed when resolving')
    event = {'sequence': len(case['events']) + 1, 'at_utc': now,
             'actor': actor.strip(), 'from': case['status'], 'to': state,
             'note': note.strip(), 'disposition': disposition,
             'provenance_verified_at_transition': state == 'RESOLVED'}
    case['status'] = state
    case['disposition'] = disposition if state == 'RESOLVED' else None
    case['events'].append(event)
    ledger['revision'] += 1
    return event


def transition(ledger_path, *, case_id, state, actor, note, incoming,
               disposition=None, expected_revision=None):
    # POSIX advisory lock serializes concurrent CLI writers.
    import fcntl
    path = Path(ledger_path)
    if path.is_symlink():
        raise ValueError('symlink ledger not allowed')
    lock_path = path.with_name(path.name + '.lock')
    if lock_path.is_symlink():
        raise ValueError('symlink lock not allowed')
    with lock_path.open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ledger = _read_json(path)
        if ledger.get('version') != '0.9.7':
            raise ValueError('unsupported ledger version')
        if expected_revision is not None and ledger['revision'] != expected_revision:
            raise ValueError('revision mismatch; reload ledger before editing')
        _validate_snapshot(ledger)
        event = _update(ledger, case_id, state, actor, note, disposition, incoming,
                        datetime.now(timezone.utc).isoformat())
        _save(path, ledger)
    return {'case_id': case_id, 'revision': ledger['revision'], 'event': event,
            'canon_registry_modified': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    init.add_argument('--snapshot', required=True)
    init.add_argument('--ledger', required=True)
    update = sub.add_parser('transition')
    update.add_argument('--ledger', required=True)
    update.add_argument('--case-id', required=True)
    update.add_argument('--to', choices=STATES, required=True)
    update.add_argument('--actor', required=True)
    update.add_argument('--note', required=True)
    update.add_argument('--disposition', choices=DISPOSITIONS)
    update.add_argument('--expected-revision', type=int)
    update.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    show = sub.add_parser('show')
    show.add_argument('--ledger', required=True)
    args = p.parse_args()
    try:
        if args.command == 'init':
            result = initialize(args.snapshot, args.ledger)
        elif args.command == 'transition':
            result = transition(args.ledger, case_id=args.case_id, state=args.to,
                                actor=args.actor, note=args.note, incoming=args.incoming,
                                disposition=args.disposition,
                                expected_revision=args.expected_revision)
        else:
            result = _read_json(args.ledger)
            _validate_snapshot(result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        p.exit(2, f'ERROR: {exc}\n')


if __name__ == '__main__':
    main()
