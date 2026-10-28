import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import event_evidence as ev
import character_participation as cp
import temporal_relationship as tr
import cross_episode_link as ce
import story_intelligence as si

class StableSchemaContract(unittest.TestCase):
    def test_default_registry(self):
        self.assertEqual(ev.new_registry()['schema_version'], '1.1.0')
    def test_legacy_registry_opt_in(self):
        self.assertEqual(ev.new_registry(schema_version='1.1.0-alpha1')['schema_version'], '1.1.0-alpha1')
    def test_default_graphs(self):
        for mod in (cp,tr,ce):
            self.assertEqual(mod.new_graph()['schema_version'], '1.1.0')
    def test_legacy_graphs(self):
        for mod in (cp,tr,ce):
            self.assertEqual(mod.new_graph(schema_version=mod.SCHEMA)['schema_version'], mod.SCHEMA)
    def test_bad_writer_versions(self):
        with self.assertRaises(ValueError): ev.new_registry(schema_version='bad')
        for mod in (cp,tr,ce):
            with self.assertRaises(ValueError): mod.new_graph(schema_version='bad')
    def test_stable_report_constant(self):
        self.assertEqual(si.SCHEMA, '1.1.0')
    def test_legacy_nested_schema_allowed(self):
        event = {'schema_version':'1.1.0-alpha1','event_id':'e','status':'candidate',
                 'evidence_kind':'mention','canon_confirmed':False,'evidence':[{}]}
        # A legacy event inside a stable registry is schema-compatible.
        # Invalid evidence is reported, not necessarily raised as an exception.
        report = ev.validate_registry(Path('/tmp'), ev.new_registry([event]))
        self.assertEqual(report['event_count'], 1)
        self.assertFalse(report['all_verified'])
        self.assertFalse(report['results'][0]['verified'])
    def test_stable_event_in_legacy_registry_rejected(self):
        event = {'schema_version':'1.1.0','event_id':'e','status':'candidate',
                 'evidence_kind':'mention','canon_confirmed':False,'evidence':[{}]}
        with self.assertRaisesRegex(ValueError,'incompatible event schema'):
            ev.validate_registry(Path('/tmp'), ev.new_registry([event],schema_version='1.1.0-alpha1'))
    def test_missing_nested_schema_rejected(self):
        event = {'event_id':'e','status':'candidate','evidence_kind':'mention',
                 'canon_confirmed':False,'evidence':[{}]}
        with self.assertRaisesRegex(ValueError,'incompatible event schema'):
            ev.validate_registry(Path('/tmp'), ev.new_registry([event]))
    def test_canon_promotion_rejected(self):
        event = {'schema_version':'1.1.0','event_id':'e','status':'candidate',
                 'evidence_kind':'mention','canon_confirmed':True,'evidence':[{}]}
        with self.assertRaisesRegex(ValueError,'cannot assert canon'):
            ev.validate_registry(Path('/tmp'), ev.new_registry([event]))

if __name__ == '__main__': unittest.main()
