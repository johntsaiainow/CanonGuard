"""Read-only CLI for reviewer-authored participation links."""
import argparse
import json
from pathlib import Path
from character_query import load_registry
from character_participation import validate_graph, query


def main(argv=None):
    parser = argparse.ArgumentParser(description='Verify/query evidence-backed character participation candidates')
    parser.add_argument('--incoming', required=True, type=Path)
    parser.add_argument('--events', required=True, type=Path)
    parser.add_argument('--characters', required=True, type=Path)
    parser.add_argument('--graph', required=True, type=Path)
    parser.add_argument('--character-id')
    parser.add_argument('--event-id')
    parser.add_argument('--relation', choices=['mentioned', 'speaker', 'witness', 'participant', 'inferred'])
    args = parser.parse_args(argv)
    try:
        events = json.loads(args.events.read_text(encoding='utf-8'))
        graph = json.loads(args.graph.read_text(encoding='utf-8'))
        characters = load_registry(args.characters)
        report = validate_graph(args.incoming, graph, events, characters)
        report['query'] = query(report, character_id=args.character_id,
                                event_id=args.event_id, relation=args.relation)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report['all_verified'] else 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
