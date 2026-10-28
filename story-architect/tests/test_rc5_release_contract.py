"""RC5 negative-path and compatibility tests. Never touches the real corpus."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import event_evidence as ev
import character_participation as cp
import temporal_relationship as tr
import cross_episode_link as ce
import story_intelligence as si

class ReleaseContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'incoming'
        self.root.mkdir()
        (self.root / 'episode.md').write_bytes(b'Line one\nLine two\n')
        self.anchor = ev.make_evidence(self.root, 'episode.md', 1)
        self.event = ev.candidate(self.root, event_id='e1', summary='reviewer candidate',
                                  evidence=self.anchor, evidence_kind='mention', episode_key='S01E01')

    def test_stable_default_and_legacy_opt_in(self):
        self.assertEqual(ev.new_registry()['schema_version'], '1.1.0')
        self.assertEqual(ev.new_registry(schema_version='1.1.0-alpha1')['schema_version'], '1.1.0-alpha1')
        for mod in (cp, tr, ce):
            self.assertEqual(mod.new_graph()['schema_version'], '1.1.0')
            self.assertEqual(mod.new_graph(schema_version=mod.SCHEMA)['schema_version'], mod.SCHEMA)

    def test_legacy_event_in_stable_registry(self):
        legacy = dict(self.event, schema_version='1.1.0-alpha1')
        result = ev.validate_registry(self.root, ev.new_registry([legacy]))
        self.assertTrue(result['all_verified'])

    def test_legacy_registry_and_event(self):
        legacy = dict(self.event, schema_version='1.1.0-alpha1')
        registry = ev.new_registry([legacy], schema_version='1.1.0-alpha1')
        self.assertTrue(ev.validate_registry(self.root, registry)['all_verified'])

    def test_stable_event_in_legacy_registry_rejected(self):
        with self.assertRaises(ValueError):
            ev.validate_registry(self.root, ev.new_registry([self.event], schema_version='1.1.0-alpha1'))

    def test_unknown_and_missing_nested_schema_rejected(self):
        for version in ('unexpected', None):
            event = dict(self.event)
            if version is None:
                del event['schema_version']
            else:
                event['schema_version'] = version
            with self.subTest(version=version), self.assertRaises(ValueError):
                ev.validate_registry(self.root, ev.new_registry([event]))

    def test_duplicate_event_id_rejected(self):
        with self.assertRaises(ValueError):
            ev.validate_registry(self.root, ev.new_registry([self.event, copy.deepcopy(self.event)]))

    def test_canon_promotion_rejected(self):
        event = dict(self.event, canon_confirmed=True)
        with self.assertRaises(ValueError):
            ev.validate_registry(self.root, ev.new_registry([event]))

    def test_stale_anchor_detected(self):
        (self.root / 'episode.md').write_bytes(b'Changed source\n')
        report = ev.validate_registry(self.root, ev.new_registry([self.event]))
        self.assertFalse(report['all_verified'])

    def test_unsafe_evidence_paths_rejected(self):
        for path in ('../outside.md', '/etc/passwd'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                ev.make_evidence(self.root, path, 1)

    def test_symlink_escape_rejected(self):
        outside = Path(self.tmp.name) / 'outside.md'
        outside.write_text('secret', encoding='utf-8')
        (self.root / 'link.md').symlink_to(outside)
        with self.assertRaises(ValueError):
            ev.make_evidence(self.root, 'link.md', 1)

    def test_graph_unknown_schema_rejected(self):
        registry = ev.new_registry([self.event])
        for mod, args in ((cp, (self.root, None, registry, [])),
                          (tr, (self.root, None, registry)),
                          (ce, (self.root, None, registry))):
            graph = mod.new_graph()
            graph['schema_version'] = 'unknown'
            arguments = list(args)
            arguments[1] = graph
            with self.subTest(module=mod.__name__), self.assertRaises(ValueError):
                mod.validate_graph(*arguments)

    def test_stable_unified_report_noncanonical(self):
        report = si.build_report(self.root, ev.new_registry([self.event]))
        self.assertEqual(report['schema_version'], '1.1.0')
        self.assertEqual(report['summary']['status'], 'VERIFIED')
        self.assertFalse(report['policy']['automatic_canon_mutation'])
        self.assertFalse(report['policy']['verified_evidence_is_canon'])

    def test_cli_invalid_json_and_missing_file(self):
        script = Path(__file__).resolve().parents[1] / 'story_intelligence.py'
        for payload in ('{bad json', None):
            input_file = Path(self.tmp.name) / 'registry.json'
            if payload is not None:
                input_file.write_text(payload, encoding='utf-8')
            elif input_file.exists():
                input_file.unlink()
            run = subprocess.run([sys.executable, str(script), '--incoming', str(self.root),
                                  '--events', str(input_file)], capture_output=True, text=True)
            with self.subTest(payload=payload):
                self.assertNotEqual(run.returncode, 0)

    def test_cli_no_overwrite_and_no_corpus_output(self):
        script = Path(__file__).resolve().parents[1] / 'story_intelligence.py'
        registry_file = Path(self.tmp.name) / 'registry.json'
        registry_file.write_text(json.dumps(ev.new_registry([self.event])), encoding='utf-8')
        existing = Path(self.tmp.name) / 'existing.json'
        existing.write_bytes(b'KEEP')
        for target in (existing, self.root / 'new.json'):
            run = subprocess.run([sys.executable, str(script), '--incoming', str(self.root),
                                  '--events', str(registry_file), '--report', str(target)],
                                 capture_output=True, text=True)
            with self.subTest(target=str(target)):
                self.assertNotEqual(run.returncode, 0)
                self.assertFalse((self.root / 'new.json').exists())
                self.assertEqual(existing.read_bytes(), b'KEEP')

if __name__ == '__main__':
    unittest.main()
