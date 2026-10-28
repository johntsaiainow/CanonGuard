"""CanonGuard v1.1 Alpha 5: read-only orchestration of evidence-backed engines."""
import argparse
import json
import sys
from pathlib import Path

from event_evidence import validate_registry
from character_participation import validate_graph as validate_participation, query as query_participation
from temporal_relationship import validate_graph as validate_temporal, query as query_temporal
from cross_episode_link import validate_graph as validate_cross, query as query_cross

SCHEMA = '1.1.0'
LEGACY_SCHEMA = '1.1.0-alpha5'


def build_report(incoming, events, *, characters=None, participation=None,
                 temporal=None, cross_episode=None, event_id=None,
                 character_id=None, episode_key=None):
    """Validate supplied datasets; absent optional graphs are explicitly skipped."""
    if participation is not None and characters is None:
        raise ValueError('participation requires --characters')
    if character_id is not None and participation is None:
        raise ValueError('--character-id requires --participation')
    if episode_key is not None and cross_episode is None:
        raise ValueError('--episode-key requires --cross-episode')
    if any(v is not None and (not isinstance(v, str) or not v.strip())
           for v in (event_id, character_id, episode_key)):
        raise ValueError('filters must be nonempty strings')
    event_report = validate_registry(incoming, events)
    validations = {'events': event_report}
    queries = {}
    if participation is not None:
        p = validate_participation(incoming, participation, events, characters)
        validations['participation'] = p
        queries['participation'] = query_participation(p, event_id=event_id,
                                                       character_id=character_id)
    if temporal is not None:
        t = validate_temporal(incoming, temporal, events)
        validations['temporal'] = t
        queries['temporal'] = query_temporal(t, event_id=event_id)
    if cross_episode is not None:
        c = validate_cross(incoming, cross_episode, events)
        validations['cross_episode'] = c
        queries['cross_episode'] = query_cross(c, event_id=event_id,
                                               episode_key=episode_key)
    all_verified = all(report['all_verified'] for report in validations.values())
    review_required = any(report.get('review_required', False)
                          for report in validations.values())
    return {'schema_version': SCHEMA,
            'policy': {'read_only_manuscripts': True,
                       'automatic_canon_mutation': False,
                       'verified_evidence_is_canon': False},
            'summary': {'all_verified': all_verified,
                        'review_required': review_required,
                        'module_count': len(validations),
                        'status': ('EVIDENCE_INVALID' if not all_verified else
                                   'REVIEW_REQUIRED' if review_required else 'VERIFIED')},
            'validations': validations, 'queries': queries,
            'skipped': [name for name, present in (
                ('participation', participation), ('temporal', temporal),
                ('cross_episode', cross_episode)) if present is None]}


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only unified evidence-backed story intelligence')
    parser.add_argument('--incoming', required=True, type=Path)
    parser.add_argument('--events', required=True, type=Path)
    parser.add_argument('--characters', type=Path)
    parser.add_argument('--participation', type=Path)
    parser.add_argument('--temporal', type=Path)
    parser.add_argument('--cross-episode', type=Path)
    parser.add_argument('--event-id')
    parser.add_argument('--character-id')
    parser.add_argument('--episode-key')
    parser.add_argument('--report', type=Path, help='Optional JSON output; existing files are never overwritten')
    args = parser.parse_args(argv)
    try:
        if args.participation and not args.characters:
            raise ValueError('--participation requires --characters')
        if args.report and args.report.exists():
            raise ValueError('report already exists; refusing to overwrite')
        characters = None
        if args.characters:
            from character_query import load_registry
            characters = load_registry(args.characters)
        report = build_report(args.incoming, _load(args.events), characters=characters,
                              participation=_load(args.participation) if args.participation else None,
                              temporal=_load(args.temporal) if args.temporal else None,
                              cross_episode=_load(args.cross_episode) if args.cross_episode else None,
                              event_id=args.event_id, character_id=args.character_id,
                              episode_key=args.episode_key)
        payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
        if args.report:
            # Exclusive creation: no clobber, even in a race. Never write inside source corpus.
            root = args.incoming.resolve()
            output = args.report.resolve()
            if output == root or root in output.parents:
                raise ValueError('report must be outside incoming corpus')
            with args.report.open('x', encoding='utf-8') as handle:
                handle.write(payload)
        else:
            sys.stdout.write(payload)
        return 0 if report['summary']['status'] == 'VERIFIED' else 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('story_intelligence: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
