import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_evidence import make_evidence, candidate, new_registry
from character_participation import make_link, new_graph, validate_graph, query


class CharacterParticipationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'S01E01.md').write_bytes(b'Carrie spoke.\nSomeone mentioned ORSIRIS.\n')
        self.anchor = make_evidence(self.root, 'S01E01.md', 1)
        self.event = candidate(self.root, event_id='evt-1', summary='Conversation',
                               evidence=self.anchor, evidence_kind='depicted_event')
        self.events = new_registry([self.event])
        self.characters = [{'character_id': 'carrie', 'canonical_name': 'Carrie Ko', 'aliases': []}]
        self.link = make_link(link_id='link-1', event_id='evt-1', character_id='carrie',
                              relation='speaker', evidence=self.anchor)

    def report(self, links=None):
        return validate_graph(self.root, new_graph([self.link] if links is None else links),
                              self.events, self.characters)

    def test_verified_link(self):
        report = self.report()
        self.assertTrue(report['all_verified'])
        self.assertFalse(report['results'][0]['canon_confirmed'])

    def test_relation_query(self):
        report = self.report()
        self.assertEqual(query(report, character_id='carrie', relation='speaker')['result_count'], 1)
        self.assertEqual(query(report, relation='participant')['result_count'], 0)

    def test_mention_is_not_participation(self):
        link = make_link(link_id='link-2', event_id='evt-1', character_id='carrie',
                         relation='mentioned', evidence=self.anchor)
        report = self.report([link])
        self.assertEqual(report['results'][0]['relation'], 'mentioned')
        self.assertNotEqual(report['results'][0]['relation'], 'participant')

    def test_unknown_character_rejected(self):
        self.link['character_id'] = 'unknown'
        with self.assertRaises(ValueError):
            self.report()

    def test_unknown_event_rejected(self):
        self.link['event_id'] = 'unknown'
        with self.assertRaises(ValueError):
            self.report()

    def test_unrelated_anchor_rejected(self):
        self.link['evidence'] = make_evidence(self.root, 'S01E01.md', 2)
        with self.assertRaises(ValueError):
            self.report()

    def test_duplicate_link_rejected(self):
        with self.assertRaises(ValueError):
            self.report([self.link, self.link])

    def test_canon_promotion_rejected(self):
        self.link['canon_confirmed'] = True
        with self.assertRaises(ValueError):
            self.report()

    def test_source_change_reported(self):
        (self.root / 'S01E01.md').write_bytes(b'Carrie left.\nSomeone mentioned ORSIRIS.\n')
        report = self.report()
        self.assertFalse(report['all_verified'])
        self.assertEqual(report['results'][0]['evidence_status'], 'LINE_CHANGED')

    def test_no_source_mutation(self):
        path = self.root / 'S01E01.md'
        before = path.read_bytes()
        self.report()
        self.assertEqual(path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
