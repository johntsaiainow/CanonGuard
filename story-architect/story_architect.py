#!/usr/bin/env python3
"""CanonGuard V1.0 RC1 Phase 3: read-only unified query CLI.

The `query` command searches narrative evidence; `continuity` queries saved
review cases. Both reuse the existing engines without changing canon state.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from narrative_federation import query as narrative_query
from unified_story_query import query as continuity_query

DEFAULT_INCOMING = Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'


def _json_file(path):
    return json.loads(Path(path).read_text(encoding='utf-8')) if path else None


def run(args):
    if args.command == 'query':
        if not (args.text or args.character):
            raise ValueError('query requires --text or --character')
        result = narrative_query(
            args.incoming, text=args.text, character=args.character,
            episode=args.episode, registry=_json_file(args.registry),
            structural=_json_file(args.structural_index),
            scene_graph=_json_file(args.scene_graph),
            chronology=_json_file(args.chronology), limit=args.limit)
        return {'interface_version': '1.0-rc1-phase3', 'mode': 'narrative', **result}

    if args.command == 'continuity':
        raw = Path(args.snapshot).read_bytes()
        snapshot = json.loads(raw)
        if args.ledger or args.anchor:
            if not (args.ledger and args.anchor):
                raise ValueError('--ledger and --anchor must be supplied together')
            ledger = _json_file(args.ledger)
            if ledger.get('snapshot_sha256') != hashlib.sha256(raw).hexdigest():
                raise ValueError('snapshot does not match audit ledger snapshot_sha256')
        result = continuity_query(
            snapshot, args.incoming, subject=args.subject, episode=args.episode,
            text=args.text, case_id=args.case_id, ledger=args.ledger,
            anchor=args.anchor, limit=args.limit)
        return {'interface_version': '1.0-rc1-phase3', 'mode': 'continuity', **result}
    raise ValueError('unsupported command')


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    narrative = commands.add_parser('query', help='Search manuscript narrative and annotate indexed evidence')
    narrative.add_argument('--incoming', type=Path, default=DEFAULT_INCOMING)
    narrative.add_argument('--episode')
    narrative.add_argument('--text')
    narrative.add_argument('--character')
    narrative.add_argument('--registry', type=Path)
    narrative.add_argument('--structural-index', type=Path)
    narrative.add_argument('--scene-graph', type=Path)
    narrative.add_argument('--chronology', type=Path)
    narrative.add_argument('--limit', type=int, default=100)

    continuity = commands.add_parser('continuity', help='Search saved continuity cases with provenance checks')
    continuity.add_argument('--incoming', type=Path, default=DEFAULT_INCOMING)
    continuity.add_argument('--snapshot', type=Path, required=True)
    continuity.add_argument('--ledger', type=Path)
    continuity.add_argument('--anchor', type=Path)
    continuity.add_argument('--subject')
    continuity.add_argument('--episode')
    continuity.add_argument('--text')
    continuity.add_argument('--case-id')
    continuity.add_argument('--limit', type=int, default=50)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = run(args)
    except (ValueError, OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f'CanonGuard query error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
