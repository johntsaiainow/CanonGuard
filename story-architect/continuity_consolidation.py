#!/usr/bin/env python3
"""V0.9.4: consolidate read-only continuity evidence into review cases."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from continuity_review import review


def consolidate(result):
    """Group V0.9.3 cross-document pairs; preserve evidence and uncertainty."""
    if result.get('version') != '0.9.3':
        raise ValueError('expected V0.9.3 continuity review result')
    cases = defaultdict(lambda: {'evidence': {}, 'pair_count': 0, 'documents': set()})
    for pair in result['candidates']:
        left, right = pair['left'], pair['right']
        statuses = tuple(sorted((left['status_mention'], right['status_mention'])))
        key = (result['subject'].casefold(), statuses)
        case = cases[key]
        case['pair_count'] += 1
        for item in (left, right):
            identity = (item['source_path'], item['source_line'], item['status_mention'], item['source_text'])
            case['evidence'][identity] = dict(item)
            case['documents'].add(item['source_path'])
    output_cases = []
    for (subject_key, statuses), data in sorted(cases.items()):
        seed = json.dumps([subject_key, statuses], ensure_ascii=True)
        case_id = 'CC-CONT-' + hashlib.sha256(seed.encode('utf-8')).hexdigest()[:12].upper()
        evidence = sorted(data['evidence'].values(), key=lambda e: (e['source_path'], e['source_line'], e['status_mention'], e['source_text']))
        output_cases.append({
            'case_id': case_id,
            'subject': result['subject'],
            'contrasting_status_mentions': list(statuses),
            'document_count': len(data['documents']),
            'documents': sorted(data['documents']),
            'evidence_count': len(evidence),
            'evidence': evidence,
            'original_pair_count': data['pair_count'],
            'review_status': 'REVIEW_REQUIRED',
            'story_order_verified': False,
            'canon_conflict_verified': False,
            'interpretation': 'CROSS_DOCUMENT_STATUS_CONTRAST',
        })
    diagnostics = [dict(d) for d in result.get('diagnostics', [])]
    incomplete = bool(diagnostics)
    return {
        'version': '0.9.4', 'read_only': True,
        'subject': result['subject'],
        'scanned_files': result['scanned_files'],
        'evidence_count': result['evidence_count'],
        'original_candidate_count': result['candidate_count'],
        'case_count': len(output_cases), 'cases': output_cases,
        'diagnostics': diagnostics,
        'coverage_status': 'INCOMPLETE' if incomplete else 'NO_REPORTED_SCAN_ERRORS',
        'policy': {
            'automatic_canon_mutation': False,
            'automatic_verification': False,
            'episode_order_is_not_story_chronology': True,
            'contrasting_mentions_are_not_verified_conflicts': True,
        },
        'limitations': [
            'inherits_v093_literal_same_line_extraction',
            'invalid_utf8_documents_skipped_by_v093',
            'no_story_chronology_inference',
            'no_version_precedence',
            'no_automatic_canon_verdict',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    parser.add_argument('--subject', default='Banshee')
    parser.add_argument('--max-evidence', type=int, default=2000)
    args = parser.parse_args()
    result = consolidate(review(args.incoming, subject=args.subject, max_evidence=args.max_evidence))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
