#!/usr/bin/env python3
"""CanonGuard V1.0 RC1: read-only, evidence-grounded unified continuity query.

Uses a saved V0.9.5 report, optionally V0.9.8 audited review ledger.
No canon verdict or story-date inference. No manuscript or ledger writes.
"""
import argparse
import json
from pathlib import Path
from evidence_provenance import verify_evidence
from review_ledger_audit import verify as verify_audit


def query(snapshot, incoming, *, subject=None, episode=None, text=None, case_id=None,
          ledger=None, anchor=None, limit=50):
    if snapshot.get('version') != '0.9.5' or not isinstance(snapshot.get('cases'), list):
        raise ValueError('requires V0.9.5 continuity snapshot with cases')
    if type(limit) is not int or limit < 1 or limit > 1000:
        raise ValueError('limit must be 1..1000')
    audit = None
    review_states = {}
    if ledger is not None or anchor is not None:
        if not (ledger and anchor):
            raise ValueError('ledger and anchor must be supplied together')
        audit = verify_audit(ledger, anchor)
        if audit['status'] != 'AUDIT_INTEGRITY_VERIFIED':
            raise ValueError('AUDIT_INTEGRITY_FAILED: ' + audit.get('reason', 'unknown'))
        state = json.loads(Path(ledger).read_text(encoding='utf-8'))
        if state.get('snapshot_sha256') is None:
            raise ValueError('audit ledger has no snapshot hash')
        # Compare to the exact snapshot bytes in CLI before calling this function.
        review_states = state.get('cases', {})
    matches = []
    total = 0
    for case in snapshot['cases']:
        if case_id and case.get('case_id') != case_id:
            continue
        if subject and subject.casefold() not in str(case.get('subject', '')).casefold():
            continue
        evidence = []
        for item in case.get('evidence', []):
            if episode and str(item.get('episode_key', '')).casefold() != episode.casefold():
                continue
            if text and text.casefold() not in str(item.get('source_text', '')).casefold():
                continue
            checked = verify_evidence(incoming, item)
            evidence.append({
                'episode_key': item.get('episode_key'),
                'source_path': item.get('source_path'),
                'source_line': item.get('source_line'),
                'source_text': item.get('source_text'),
                'status_mention': item.get('status_mention'),
                'provenance_status': checked['status'],
                'provenance_reason': checked['reason'],
            })
        if not evidence:
            continue
        total += len(evidence)
        matches.append({
            'case_id': case.get('case_id'), 'subject': case.get('subject'),
            'contrasting_status_mentions': case.get('contrasting_status_mentions'),
            'case_review_status': review_states.get(case.get('case_id'), {}).get('status', case.get('review_status')),
            'case_review_disposition': review_states.get(case.get('case_id'), {}).get('disposition'),
            'story_order_verified': False, 'canon_conflict_verified': False,
            'evidence': evidence,
        })
    # Limit evidence, not just cases; preserve stable input order.
    remaining = limit
    limited = []
    for case in matches:
        if remaining <= 0:
            break
        portion = case['evidence'][:remaining]
        limited.append({**case, 'evidence': portion})
        remaining -= len(portion)
    return {
        'version': '1.0-rc1', 'read_only': True,
        'query': {'subject': subject, 'episode': episode, 'text': text, 'case_id': case_id},
        'matched_case_count': len(matches), 'matched_evidence_count': total,
        'returned_evidence_count': sum(len(c['evidence']) for c in limited),
        'truncated': total > limit, 'audit': audit,
        'cases': limited, 'canon_conflict_verified': False,
        'limitations': ['continuity_snapshot_only', 'not_a_general_character_or_scene_search',
                        'evidence_verification_does_not_verify_canon',
                        'no_story_date_inference', 'snapshot_may_be_stale'],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot', required=True)
    p.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    p.add_argument('--subject')
    p.add_argument('--episode')
    p.add_argument('--text')
    p.add_argument('--case-id')
    p.add_argument('--ledger')
    p.add_argument('--anchor')
    p.add_argument('--limit', type=int, default=50)
    args = p.parse_args()
    path = Path(args.snapshot)
    raw = path.read_bytes()
    snapshot = json.loads(raw)
    if args.ledger or args.anchor:
        import hashlib
        if not (args.ledger and args.anchor):
            p.error('--ledger and --anchor must be supplied together')
        ledger = json.loads(Path(args.ledger).read_text(encoding='utf-8'))
        if ledger.get('snapshot_sha256') != hashlib.sha256(raw).hexdigest():
            p.error('snapshot does not match audit ledger snapshot_sha256')
    result = query(snapshot, args.incoming, subject=args.subject, episode=args.episode,
                   text=args.text, case_id=args.case_id, ledger=args.ledger,
                   anchor=args.anchor, limit=args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
