import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canon_rules import RegistryError, active_rules, load_registry

BASE = {
    'schema_version': '0.9',
    'rules': [{'rule_id': 'R1', 'subject': 'Banshee', 'predicate': 'status',
               'value': 'NOT_COMPLETED', 'scope': {'through_episode': 'S02E05'},
               'status': 'REVIEW_REQUIRED', 'sources': []}]
}

class CanonRulesTests(unittest.TestCase):
    def load(self, obj):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'registry.json'
            p.write_text(json.dumps(obj), encoding='utf-8')
            before = p.read_bytes()
            result = load_registry(p)
            self.assertEqual(before, p.read_bytes())
            return result

    def test_draft_is_not_active(self):
        self.assertEqual(active_rules(self.load(BASE)), [])

    def test_verified_requires_source(self):
        data = copy.deepcopy(BASE)
        data['rules'][0]['status'] = 'VERIFIED'
        with self.assertRaises(RegistryError): self.load(data)

    def test_verified_with_source(self):
        data = copy.deepcopy(BASE)
        data['rules'][0]['status'] = 'VERIFIED'
        data['rules'][0]['sources'] = [{'source_path': 'canon/approved.md', 'source_line': 12}]
        self.assertEqual(len(active_rules(self.load(data))), 1)

    def test_duplicate_rule_rejected(self):
        data = copy.deepcopy(BASE)
        data['rules'].append(copy.deepcopy(data['rules'][0]))
        with self.assertRaises(RegistryError): self.load(data)

    def test_bad_scope_rejected(self):
        data = copy.deepcopy(BASE)
        data['rules'][0]['scope']['story_date'] = '2025-04-01'
        with self.assertRaises(RegistryError): self.load(data)

    def test_invalid_source_rejected(self):
        data = copy.deepcopy(BASE)
        data['rules'][0]['sources'] = [{'source_path': 'x.md', 'source_line': 0}]
        with self.assertRaises(RegistryError): self.load(data)

    def test_invalid_status_rejected(self):
        data = copy.deepcopy(BASE)
        data['rules'][0]['status'] = 'AUTO_VERIFIED'
        with self.assertRaises(RegistryError): self.load(data)

if __name__ == '__main__': unittest.main()
