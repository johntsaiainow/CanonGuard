#!/usr/bin/env python3
"""CanonGuard V0.9.6: read-only, byte-exact evidence provenance verification.

Input: a saved V0.9.5 continuity_integrity JSON report. The tool does not
rewrite manuscripts, reports, canon rules, or snapshots.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HEX64 = re.compile(r'^[0-9a-fA-F]{64}$')
STATES = ('VERIFIED', 'SOURCE_CHANGED', 'LINE_CHANGED', 'SOURCE_MISSING', 'UNVERIFIABLE')


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _safe_source(root, relative):
    if not isinstance(relative, str) or not relative or '\\' in relative:
        return None
    rel = Path(relative)
    if rel.is_absolute() or any(part in ('.', '..') for part in rel.parts):
        return None
    target = root / rel
    # Reject symlinks at every path level, even when they point inside root.
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            return None
    if not target.resolve().is_relative_to(root):
        return None
    return target


def _valid_digest(value):
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def verify_evidence(incoming, evidence):
    """Verify one saved evidence record against original file bytes."""
    root = Path(incoming).resolve()
    if not isinstance(evidence, dict):
        evidence = {}
    path = evidence.get('source_path')
    number = evidence.get('source_line')
    expected_source = evidence.get('source_sha256')
    expected_line = evidence.get('source_line_sha256')
    result = {'source_path': path, 'source_line': number, 'status': 'UNVERIFIABLE',
              'reason': 'INVALID_OR_MISSING_PROVENANCE', 'expected_source_sha256': expected_source,
              'expected_line_sha256': expected_line}
    if not (_valid_digest(expected_source) and _valid_digest(expected_line)
            and type(number) is int and number > 0):
        return result
    target = _safe_source(root, path)
    if target is None:
        result['reason'] = 'UNSAFE_SOURCE_PATH'
        return result
    try:
        data = target.read_bytes()
    except FileNotFoundError:
        result.update(status='SOURCE_MISSING', reason='SOURCE_NOT_FOUND')
        return result
    except (OSError, IsADirectoryError):
        result['reason'] = 'SOURCE_UNREADABLE'
        return result
    actual_source = _hash(data)
    result['actual_source_sha256'] = actual_source
    lines = data.splitlines()  # Match source_integrity.load_source byte-line contract.
    if number > len(lines):
        result.update(status='LINE_CHANGED', reason='LINE_NO_LONGER_EXISTS')
        return result
    actual_line = _hash(lines[number - 1])
    result['actual_line_sha256'] = actual_line
    if actual_line.lower() != expected_line.lower():
        result.update(status='LINE_CHANGED', reason='EVIDENCE_LINE_BYTES_DIFFER')
    elif actual_source.lower() != expected_source.lower():
        result.update(status='SOURCE_CHANGED', reason='OTHER_SOURCE_BYTES_DIFFER')
    else:
        result.update(status='VERIFIED', reason='SOURCE_AND_LINE_MATCH')
    return result


def verify_report(incoming, snapshot):
    """Verify each distinct evidence occurrence from a V0.9.5 snapshot."""
    if not isinstance(snapshot, dict) or snapshot.get('version') != '0.9.5':
        raise ValueError('expected a V0.9.5 continuity integrity report')
    if not isinstance(snapshot.get('cases'), list):
        raise ValueError('snapshot must include cases array')
    root = Path(incoming).resolve()
    if not root.is_dir():
        raise ValueError(f'incoming directory does not exist: {root}')
    results = []
    seen = set()
    for case in snapshot['cases']:
        if not isinstance(case, dict) or not isinstance(case.get('evidence'), list):
            raise ValueError('each case must contain evidence array')
        for evidence in case['evidence']:
            if not isinstance(evidence, dict):
                evidence = {}
            identity = (str(evidence.get('source_path')), str(evidence.get('source_line')),
                        str(evidence.get('status_mention')), str(evidence.get('source_line_sha256')))
            if identity in seen:
                continue
            seen.add(identity)
            item = verify_evidence(root, evidence)
            item['episode_key'] = evidence.get('episode_key')
            item['status_mention'] = evidence.get('status_mention')
            item['case_ids'] = sorted({c.get('case_id') for c in snapshot['cases']
                if isinstance(c, dict) and isinstance(c.get('evidence'), list)
                and any(isinstance(e, dict) and
                        (str(e.get('source_path')), str(e.get('source_line')),
                         str(e.get('status_mention')), str(e.get('source_line_sha256'))) == identity
                        for e in c['evidence']) and isinstance(c.get('case_id'), str)})
            results.append(item)
    results.sort(key=lambda r: (str(r['source_path']), str(r['source_line']), str(r.get('status_mention'))))
    counts = Counter(item['status'] for item in results)
    return {'version': '0.9.6', 'read_only': True, 'snapshot_version': '0.9.5',
            'verification_count': len(results), 'status_counts': {s: counts[s] for s in STATES},
            'all_verified': bool(results) and counts['VERIFIED'] == len(results),
            'canon_conflict_verified': False, 'story_order_verified': False,
            'verification': results,
            'limitations': ['line_numbers_are_not_relocated', 'line_hashes_use_original_byte_lines',
                            'no_automatic_canon_verdict', 'source_changed_does_not_invalidate_unchanged_line']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    p.add_argument('--snapshot', required=True, help='Saved V0.9.5 JSON report')
    args = p.parse_args()
    with open(args.snapshot, encoding='utf-8') as stream:
        snapshot = json.load(stream)
    print(json.dumps(verify_report(args.incoming, snapshot), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
