"""Read-only CLI for reviewer-authored cross-episode event links."""
import argparse
import json
import sys
from pathlib import Path

from cross_episode_link import RELATIONS, query, validate_graph


def main(argv=None):
    parser = argparse.ArgumentParser(description='Verify/query cross-episode event link candidates')
    parser.add_argument('--incoming', required=True, type=Path)
    parser.add_argument('--events', required=True, type=Path)
    parser.add_argument('--graph', required=True, type=Path)
    parser.add_argument('--event-id')
    parser.add_argument('--episode-key')
    parser.add_argument('--relation', choices=sorted(RELATIONS))
    args = parser.parse_args(argv)
    try:
        events = json.loads(args.events.read_text(encoding='utf-8'))
        graph = json.loads(args.graph.read_text(encoding='utf-8'))
        report = validate_graph(args.incoming, graph, events)
        result = {'validation': report,
                  'query': query(report, event_id=args.event_id,
                                 episode_key=args.episode_key,
                                 relation=args.relation)}
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if report['all_verified'] else 2
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('cross_episode_query: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
