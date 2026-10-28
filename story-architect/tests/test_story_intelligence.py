import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_evidence import make_evidence, candidate, new_registry
from character_participation import make_link as participation_link, new_graph as participation_graph
from temporal_relationship import make_link as temporal_link, new_graph as temporal_graph
from cross_episode_link import make_link as cross_link, new_graph as cross_graph
from story_intelligence import build_report, main


class StoryIntelligenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'E1.md').write_bytes(b'Carrie enters.\n')
        (self.root / 'E2.md').write_bytes(b'Carrie returns.\n')
        a = make_evidence(self.root, 'E1.md', 1)
        b = make_evidence(self.root, 'E2.md', 1)
        self.events = new_registry([
            candidate(self.root, event_id='a', summary='First', evidence=a,
                      evidence_kind='depicted_event', episode_key='S01E01'),
            candidate(self.root, event_id='b', summary='Second', evidence=b,
                      evidence_kind='depicted_event', episode_key='S01E02')])
        self.characters = [{'character_id': 'carrie', 'canonical_name': 'Carrie', 'aliases': []}]
        self.participation = participation_graph([participation_link(
            link_id='p', event_id='a', character_id='carrie', relation='participant', evidence=a)])
        self.temporal = temporal_graph([temporal_link(
            link_id='t', left_event_id='a', right_event_id='b', relation='BEFORE', evidence=a)])
        self.cross = cross_graph([cross_link(
            link_id='c', left_event_id='a', right_event_id='b',
            relation='RELATED_EVENT', left_evidence=a, right_evidence=b)])

    def build(self, **kwargs):
        return build_report(self.root, self.events, **kwargs)

    def test_events_only(self):
        r = self.build()
        self.assertEqual(r['summary']['status'], 'VERIFIED')
        self.assertEqual(r['summary']['module_count'], 1)
        self.assertEqual(len(r['skipped']), 3)

    def test_all_modules(self):
        r = self.build(characters=self.characters, participation=self.participation,
                       temporal=self.temporal, cross_episode=self.cross)
        self.assertEqual(r['summary']['status'], 'VERIFIED')
        self.assertEqual(r['summary']['module_count'], 4)

    def test_filters(self):
        r = self.build(characters=self.characters, participation=self.participation,
                       temporal=self.temporal, cross_episode=self.cross,
                       event_id='a', character_id='carrie', episode_key='S01E01')
        self.assertEqual(r['queries']['participation']['result_count'], 1)
        self.assertEqual(r['queries']['cross_episode']['result_count'], 1)

    def test_unknown_event_filter_is_empty(self):
        r = self.build(temporal=self.temporal, event_id='absent')
        self.assertEqual(r['queries']['temporal']['result_count'], 0)

    def test_missing_characters_rejected(self):
        with self.assertRaises(ValueError):
            self.build(participation=self.participation)

    def test_invalid_character_filter_rejected(self):
        with self.assertRaises(ValueError):
            self.build(character_id='carrie')

    def test_invalid_episode_filter_rejected(self):
        with self.assertRaises(ValueError):
            self.build(episode_key='S01E01')

    def test_source_change_fails_closed(self):
        (self.root / 'E1.md').write_bytes(b'Changed.\n')
        r = self.build(temporal=self.temporal)
        self.assertEqual(r['summary']['status'], 'EVIDENCE_INVALID')

    def test_no_source_mutation(self):
        before = (self.root / 'E1.md').read_bytes()
        self.build(temporal=self.temporal)
        self.assertEqual((self.root / 'E1.md').read_bytes(), before)

    def test_cli_stdout_and_exit(self):
        events_path = self.root.parent / (self.root.name + '-events.json')
        events_path.write_text(json.dumps(self.events), encoding='utf-8')
        self.addCleanup(events_path.unlink)
        self.assertEqual(main(['--incoming', str(self.root), '--events', str(events_path)]), 0)

    def test_cli_no_overwrite(self):
        events_path = self.root / 'events.json'
        events_path.write_text(json.dumps(self.events), encoding='utf-8')
        output = self.root / 'report.json'
        output.write_text('KEEP', encoding='utf-8')
        self.assertEqual(main(['--incoming', str(self.root), '--events', str(events_path),
                               '--report', str(output)]), 2)
        self.assertEqual(output.read_text(), 'KEEP')

    def test_cli_rejects_report_inside_corpus(self):
        events_path = self.root / 'events.json'
        events_path.write_text(json.dumps(self.events), encoding='utf-8')
        self.assertEqual(main(['--incoming', str(self.root), '--events', str(events_path),
                               '--report', str(self.root / 'new.json')]), 2)
        self.assertFalse((self.root / 'new.json').exists())


if __name__ == '__main__':
    unittest.main()
