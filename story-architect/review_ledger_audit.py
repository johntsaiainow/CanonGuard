#!/usr/bin/env python3
"""CanonGuard V0.9.8: audited review ledger, separate from canon/manuscripts.

Migrate a V0.9.7 ledger to a NEW V0.9.8 ledger; leave the old ledger
unchanged. A separate anchor JSON provides an independently stored digest.
Hashes detect accidental or unauthorized edits only while the anchor remains
trusted; this is not a signature or an append-only external audit service.
"""
import argparse
import copy
import fcntl
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from continuity_case_review import (_atomic_new, _digest, _load_snapshot,
                                    _read_json, _save, _update, _validate_snapshot)

VERSION = '0.9.8'
ZERO = '0' * 64


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def entries(ledger):
    """Deterministic event order: global sequence for new events; migration order for old."""
    return ledger['audit']['entries']


def _record(case_id, event, prev):
    item = {'case_id': case_id, 'event': copy.deepcopy(event), 'previous_hash': prev}
    item['event_hash'] = digest(item)
    return item


def _content_hash(ledger):
    return digest({k: v for k, v in ledger.items() if k != 'audit'})


def _audit_hash(ledger):
    return digest({'version': VERSION, 'source_ledger_sha256': ledger['audit']['source_ledger_sha256'],
                   'entries': entries(ledger), 'content_hash': _content_hash(ledger)})


def _anchor(ledger):
    return {'version': VERSION, 'ledger_sha256': _audit_hash(ledger),
            'revision': ledger['revision'], 'snapshot_sha256': ledger['snapshot_sha256'],
            'head_hash': ledger['audit']['head_hash']}


def migrate(old_path, new_path, anchor_path):
    old_path, new_path, anchor_path = map(Path, (old_path, new_path, anchor_path))
    if len({p.resolve() for p in (old_path, new_path, anchor_path)}) != 3:
        raise ValueError('source, destination and anchor must be distinct')
    raw = old_path.read_bytes()
    old = json.loads(raw)
    if old.get('version') != '0.9.7':
        raise ValueError('expected V0.9.7 source ledger')
    _validate_snapshot(old)
    ledger = copy.deepcopy(old)
    ledger['version'] = VERSION
    ledger['audit'] = {'source_ledger_sha256': _digest(raw), 'entries': [], 'head_hash': ZERO}
    for cid in sorted(ledger['cases']):
        for event in ledger['cases'][cid]['events']:
            rec = _record(cid, event, ledger['audit']['head_hash'])
            ledger['audit']['entries'].append(rec)
            ledger['audit']['head_hash'] = rec['event_hash']
    verify_structure(ledger)
    if new_path.exists() or new_path.is_symlink() or anchor_path.exists() or anchor_path.is_symlink():
        raise FileExistsError('destination ledger/anchor exists; refusing overwrite')
    # Create anchor before ledger: incomplete migration fails closed.
    _atomic_new(anchor_path, _anchor(ledger))
    _atomic_new(new_path, ledger)
    return {'version': VERSION, 'ledger': str(new_path), 'anchor': str(anchor_path),
            'audit_entries': len(entries(ledger)), 'revision': ledger['revision']}


def verify_structure(ledger):
    if ledger.get('version') != VERSION or not isinstance(ledger.get('audit'), dict):
        raise ValueError('unsupported ledger version')
    _validate_snapshot(ledger)
    if ledger.get('automatic_canon_mutation') is not False or ledger.get('read_only_manuscripts') is not True:
        raise ValueError('unsafe policy flags')
    expected = []
    for cid in sorted(ledger['cases']):
        case = ledger['cases'][cid]
        history = case['events']
        for i, ev in enumerate(history, 1):
            if ev.get('sequence') != i:
                raise ValueError('invalid event sequence')
            if i > 1 and ev.get('from') != history[i-2].get('to'):
                raise ValueError('broken case state history')
            expected.append((cid, ev))
        if case['status'] != (history[-1]['to'] if history else 'OPEN'):
            raise ValueError('case status does not match event history')
        if case['disposition'] != (history[-1]['disposition'] if history and case['status'] == 'RESOLVED' else None):
            raise ValueError('case disposition mismatch')
    if ledger['revision'] != len(expected):
        raise ValueError('revision/event count mismatch')
    observed = [(x['case_id'], x['event']) for x in entries(ledger)]
    if sorted(observed, key=lambda x: (x[0], x[1]['sequence'])) != sorted(expected, key=lambda x: (x[0], x[1]['sequence'])):
        raise ValueError('audit entries do not match case histories')
    prev = ZERO
    for item in entries(ledger):
        if item['previous_hash'] != prev:
            raise ValueError('broken hash chain')
        if item['event_hash'] != digest({k: v for k, v in item.items() if k != 'event_hash'}):
            raise ValueError('event hash mismatch')
        prev = item['event_hash']
    if ledger['audit']['head_hash'] != prev:
        raise ValueError('head hash mismatch')
    return True


def verify(ledger_path, anchor_path):
    ledger, anchor = _read_json(ledger_path), _read_json(anchor_path)
    try:
        verify_structure(ledger)
        if anchor != _anchor(ledger):
            raise ValueError('trusted anchor mismatch')
        return {'version': VERSION, 'status': 'AUDIT_INTEGRITY_VERIFIED',
                'revision': ledger['revision'], 'audit_entries': len(entries(ledger)),
                'head_hash': ledger['audit']['head_hash'], 'snapshot_sha256': ledger['snapshot_sha256']}
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        return {'version': VERSION, 'status': 'AUDIT_INTEGRITY_FAILED', 'reason': str(exc)}


def transition_audited(ledger_path, anchor_path, *, case_id, state, actor, note,
                       incoming, disposition=None, expected_revision=None):
    """Single writer lock. Anchor is updated after ledger; crash fails closed."""
    ledger_path, anchor_path = Path(ledger_path), Path(anchor_path)
    if ledger_path.is_symlink() or anchor_path.is_symlink():
        raise ValueError('symlink ledger/anchor prohibited')
    lock = ledger_path.with_name(ledger_path.name + '.lock')
    if lock.is_symlink():
        raise ValueError('symlink lock prohibited')
    with lock.open('a+b') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        result = verify(ledger_path, anchor_path)
        if result['status'] != 'AUDIT_INTEGRITY_VERIFIED':
            raise ValueError('AUDIT_INTEGRITY_FAILED: ' + result['reason'])
        ledger = _read_json(ledger_path)
        if expected_revision is not None and expected_revision != ledger['revision']:
            raise ValueError('revision mismatch')
        event = _update(ledger, case_id, state, actor, note, disposition, incoming,
                        datetime.now(timezone.utc).isoformat())
        item = _record(case_id, event, ledger['audit']['head_hash'])
        entries(ledger).append(item)
        ledger['audit']['head_hash'] = item['event_hash']
        verify_structure(ledger)
        _save(ledger_path, ledger)
        _save(anchor_path, _anchor(ledger))
        return {'version': VERSION, 'revision': ledger['revision'], 'event_hash': item['event_hash'],
                'canon_registry_modified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    m = sub.add_parser('migrate')
    m.add_argument('--source', required=True)
    m.add_argument('--ledger', required=True)
    m.add_argument('--anchor', required=True)
    v = sub.add_parser('verify')
    v.add_argument('--ledger', required=True)
    v.add_argument('--anchor', required=True)
    t = sub.add_parser('transition')
    t.add_argument('--ledger', required=True)
    t.add_argument('--anchor', required=True)
    t.add_argument('--case-id', required=True)
    t.add_argument('--to', required=True, choices=('OPEN', 'UNDER_REVIEW', 'DEFERRED', 'RESOLVED'))
    t.add_argument('--actor', required=True)
    t.add_argument('--note', required=True)
    t.add_argument('--disposition', choices=('MANUSCRIPT_REVISION_NEEDED', 'ACCEPTED_AS_INTENTIONAL', 'NO_CONFLICT', 'SUPERSEDED_DRAFT'))
    t.add_argument('--expected-revision', type=int)
    t.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    args = parser.parse_args()
    try:
        if args.command == 'migrate':
            out = migrate(args.source, args.ledger, args.anchor)
        elif args.command == 'verify':
            out = verify(args.ledger, args.anchor)
        else:
            out = transition_audited(args.ledger, args.anchor, case_id=args.case_id,
                                     state=args.to, actor=args.actor, note=args.note,
                                     incoming=args.incoming, disposition=args.disposition,
                                     expected_revision=args.expected_revision)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        if out.get('status') == 'AUDIT_INTEGRITY_FAILED':
            parser.exit(2)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2, f'ERROR: {exc}\n')


if __name__ == '__main__':
    main()
