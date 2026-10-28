#!/usr/bin/env python3
"""Canon Rules Registry V0.9: validated, read-only rule loading."""
import argparse
import json
from pathlib import Path

SCHEMA = '0.9'
STATUSES = {'DRAFT', 'REVIEW_REQUIRED', 'VERIFIED', 'REJECTED'}

class RegistryError(ValueError):
    pass

def load_registry(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema_version') != SCHEMA:
        raise RegistryError('Unsupported registry schema_version')
    rules = data.get('rules')
    if not isinstance(rules, list):
        raise RegistryError('rules must be an array')
    seen = set()
    for i, rule in enumerate(rules):
        if not isinstance(rule, dict):
            raise RegistryError(f'rules[{i}] must be an object')
        rid = rule.get('rule_id')
        if not isinstance(rid, str) or not rid.strip() or rid in seen:
            raise RegistryError(f'rules[{i}]: missing or duplicate rule_id')
        seen.add(rid)
        if rule.get('status') not in STATUSES:
            raise RegistryError(f'{rid}: invalid status')
        for field in ('subject', 'predicate', 'value'):
            if not isinstance(rule.get(field), str) or not rule[field].strip():
                raise RegistryError(f'{rid}: invalid {field}')
        scope = rule.get('scope')
        if not isinstance(scope, dict):
            raise RegistryError(f'{rid}: scope must be object')
        if set(scope) - {'episode_keys', 'through_episode'}:
            raise RegistryError(f'{rid}: unknown scope fields')
        if 'episode_keys' in scope and (not isinstance(scope['episode_keys'], list) or not all(isinstance(x, str) and x for x in scope['episode_keys'])):
            raise RegistryError(f'{rid}: invalid episode_keys')
        if 'through_episode' in scope and (not isinstance(scope['through_episode'], str) or not scope['through_episode']):
            raise RegistryError(f'{rid}: invalid through_episode')
        sources = rule.get('sources')
        if not isinstance(sources, list):
            raise RegistryError(f'{rid}: sources must be array')
        for src in sources:
            if not isinstance(src, dict) or not isinstance(src.get('source_path'), str) or not src['source_path'].strip() or not isinstance(src.get('source_line'), int) or isinstance(src.get('source_line'), bool) or src['source_line'] < 1:
                raise RegistryError(f'{rid}: invalid source reference')
        if rule['status'] == 'VERIFIED' and not sources:
            raise RegistryError(f'{rid}: VERIFIED rule requires source evidence')
    return data

def active_rules(data):
    return [r for r in data['rules'] if r['status'] == 'VERIFIED']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default=str(Path(__file__).with_name('canon_rules_registry.json')))
    parser.add_argument('--verified-only', action='store_true')
    args = parser.parse_args()
    data = load_registry(args.registry)
    rules = active_rules(data) if args.verified_only else data['rules']
    print(json.dumps({'version': SCHEMA, 'read_only': True, 'count': len(rules), 'rules': rules}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
