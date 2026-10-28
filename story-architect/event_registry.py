#!/usr/bin/env python3
"""Review event candidates stored in a separate JSON registry (read-only)."""
import argparse
import json
from pathlib import Path
from event_evidence import validate_registry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', type=Path, required=True)
    parser.add_argument('--registry', type=Path, required=True)
    parser.add_argument('--verify', action='store_true', required=True)
    args = parser.parse_args(argv)
    registry = json.loads(args.registry.read_text(encoding='utf-8'))
    result = validate_registry(args.incoming, registry)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['all_verified'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
