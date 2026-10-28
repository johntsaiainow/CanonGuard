#!/usr/bin/env python3
"""V0.9.5 continuity review with read-only source integrity recovery."""
import argparse
import json
from pathlib import Path
from continuity_review import review
from continuity_consolidation import consolidate


def review_with_integrity(incoming, *, subject='Banshee', max_evidence=2000):
    raw = review(incoming, subject=subject, max_evidence=max_evidence, recover_invalid_utf8=True)
    result = consolidate(raw)
    recovered = [d for d in result['diagnostics'] if d['issue'] == 'INVALID_UTF8_RECOVERED']
    limits = [d for d in result['diagnostics'] if d['issue'] != 'INVALID_UTF8_RECOVERED']
    result.update(version='0.9.5', recovered_source_count=len(recovered),
                  coverage_status='LIMITED' if limits else 'SCANNED_WITH_RECOVERY' if recovered else 'NO_REPORTED_SCAN_ERRORS',
                  source_integrity={'algorithm': 'SHA-256', 'recovery': 'UTF8_SURROGATEESCAPE_BYTE_ESCAPES',
                                    'source_bytes_modified': False},
                  limitations=result['limitations'] + ['invalid_bytes_not_interpreted_as_text',
                      'coverage_applies_to_episode_labelled_markdown_only',
                      'no_automatic_canon_verdict'])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    p.add_argument('--subject', default='Banshee')
    p.add_argument('--max-evidence', type=int, default=2000)
    args = p.parse_args()
    print(json.dumps(review_with_integrity(args.incoming, subject=args.subject, max_evidence=args.max_evidence), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
