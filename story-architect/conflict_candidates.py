#!/usr/bin/env python3
"""V0.9.2: context-aware, read-only canon conflict candidate discovery."""

import argparse
import json
import re
from pathlib import Path

from canon_rules import load_registry

TRIGGERS = {
    ('prototype_status', 'NOT_COMPLETED'): [
        ('DEPLOYMENT_MENTION',
         r'(?:出廠|已完成|正式部署|投入實戰|參戰|首次出擊|實戰部署)'),
        ('PILOT_MENTION',
         r'(?:駕駛|操縱|試飛|起飛|墜機)'),
    ]
}


def episode_in_scope(episode, scope):
    """Compare episode labels only, never infer story chronology."""
    match = re.fullmatch(r'S(\d{2})E(\d{2})', episode)

    if not match:
        return False

    if 'episode_keys' in scope:
        return episode in scope['episode_keys']

    if 'through_episode' in scope:
        bound = re.fullmatch(
            r'S(\d{2})E(\d{2})',
            scope['through_episode']
        )
        return bool(
            bound
            and tuple(map(int, match.groups()))
            <= tuple(map(int, bound.groups()))
        )

    return False


def find_subject_lines(lines, subject_rx, start, end):
    """Return 1-based subject line numbers in [start, end)."""
    return [
        n for n in range(start, end)
        if subject_rx.search(lines[n - 1])
    ]


def scan(registry, incoming, *, include_unverified=False,
         context_lines=2):
    """Discover literal evidence candidates without canon adjudication."""
    if context_lines < 0 or context_lines > 20:
        raise ValueError('context_lines must be between 0 and 20')

    incoming = Path(incoming).resolve()
    registry_data = load_registry(registry)
    findings = []

    for rule in registry_data['rules']:
        if rule['status'] != 'VERIFIED' and not include_unverified:
            continue

        patterns = TRIGGERS.get(
            (rule['predicate'], rule['value']), []
        )
        if not patterns:
            continue

        subject_rx = re.compile(
            r'(?<![A-Za-z0-9_])'
            + re.escape(rule['subject'])
            + r'(?![A-Za-z0-9_])',
            re.I
        )

        for path in sorted(incoming.rglob('*.md')):
            if path.is_symlink() or not path.is_file():
                continue

            match = re.search(
                r'(?i)(?<![A-Za-z0-9])S(\d{1,2})E(\d{1,2})(?!\d)',
                path.stem
            )
            if not match:
                continue

            episode = (
                f'S{int(match.group(1)):02d}'
                f'E{int(match.group(2)):02d}'
            )

            if not episode_in_scope(episode, rule['scope']):
                continue

            lines = path.read_bytes().decode(
                'utf-8', errors='surrogateescape'
            ).splitlines()

            for trigger_type, trigger_pattern in patterns:
                trigger_rx = re.compile(trigger_pattern, re.I)

                for trigger_index, text in enumerate(lines):
                    trigger_match = trigger_rx.search(text)
                    if not trigger_match:
                        continue

                    trigger_line = trigger_index + 1

                    # The context window is bounded and never crosses files.
                    lo = max(1, trigger_line - context_lines)
                    hi = min(len(lines), trigger_line + context_lines)

                    subject_lines = find_subject_lines(
                        lines, subject_rx, lo, hi + 1
                    )
                    if not subject_lines:
                        continue

                    # One nearest subject per trigger occurrence.
                    subject_line = min(
                        subject_lines,
                        key=lambda n: (
                            abs(n - trigger_line), n
                        )
                    )

                    relation = (
                        'SAME_LINE'
                        if subject_line == trigger_line
                        else 'NEARBY_CONTEXT'
                    )

                    evidence = [
                        {
                            'line': n,
                            'text': lines[n - 1]
                        }
                        for n in range(lo, hi + 1)
                    ]

                    findings.append({
                        'rule_id': rule['rule_id'],
                        'rule_status': rule['status'],
                        'episode_key': episode,
                        'source_path': path.relative_to(
                            incoming
                        ).as_posix(),
                        'source_line': trigger_line,
                        'subject_line': subject_line,
                        'trigger_type': trigger_type,
                        'trigger_text': trigger_match.group(0),
                        'match_relation': relation,
                        'source_text': text.strip(),
                        'context_window': {
                            'start_line': lo,
                            'end_line': hi,
                            'lines': evidence
                        },
                        'candidate_status': 'REVIEW_REQUIRED',
                        'canon_conflict_verified': False,
                    })

    findings.sort(key=lambda x: (
        x['episode_key'],
        x['source_path'],
        x['source_line'],
        x['rule_id']
    ))

    return {
        'version': '0.9.2',
        'read_only': True,
        'unverified_rules_included': include_unverified,
        'context_lines': context_lines,
        'candidate_count': len(findings),
        'candidates': findings,
        'policy': {
            'automatic_verification': False,
            'automatic_canon_mutation': False,
            'episode_order_is_not_story_chronology': True,
            'literal_match_is_not_a_canon_verdict': True,
            'negation_and_quotation_require_review': True,
        },
        'limitations': [
            'literal_trigger_matching',
            'bounded_context_only',
            'no_negation_or_quotation_interpretation',
            'episode_scope_not_story_chronology',
            'no_automatic_canon_verdict',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parent

    parser.add_argument(
        '--registry', default=str(base / 'canon_rules_registry.json')
    )
    parser.add_argument(
        '--incoming',
        default=str(
            Path.home()
            / 'StoryArchitect-Staging/Combat-Cinderella/incoming'
        )
    )
    parser.add_argument('--include-unverified', action='store_true')
    parser.add_argument(
        '--context-lines', type=int, default=2,
        help='Lines on each side of a trigger (0-20)'
    )

    args = parser.parse_args()

    result = scan(
        args.registry,
        args.incoming,
        include_unverified=args.include_unverified,
        context_lines=args.context_lines,
    )
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
