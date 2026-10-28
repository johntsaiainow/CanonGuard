"""Read-only CLI for evidence-backed candidate temporal relationships."""
import argparse
import json
from pathlib import Path
from temporal_relationship import RELATIONS, validate_graph, query


def main(argv=None):
    parser = argparse.ArgumentParser(description='Verify and query candidate temporal event relations')
    parser.add_argument('--incoming', required=True, type=Path)
    parser.add_argument('--events', required=True, type=Path)
    parser.add_argument('--graph', required=True, type=Path)
    parser.add_argument('--event-id')
    parser.add_argument('--relation', choices=sorted(RELATIONS))
    args = parser.parse_args(argv)
    try:
        events = json.loads(args.events.read_text(encoding='utf-8'))
        graph = json.loads(args.graph.read_text(encoding='utf-8'))
        report = validate_graph(args.incoming, graph, events)
        report['query'] = query(report, event_id=args.event_id, relation=args.relation)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report['all_verified'] and not report['review_required'] else 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
