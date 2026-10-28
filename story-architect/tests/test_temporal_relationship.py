import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_evidence import make_evidence, candidate, new_registry
from temporal_relationship import make_link, new_graph, validate_graph, query


class TemporalRelationshipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'S01E01.md').write_bytes(b'Event A.\nEvent B.\nEvent C.\n')
        self.anchors = [make_evidence(self.root, 'S01E01.md', i) for i in (1, 2, 3)]
        self.events = new_registry([
            candidate(self.root, event_id=key, summary=key, evidence=anchor,
                      evidence_kind='depicted_event')
            for key, anchor in zip(('A', 'B', 'C'), self.anchors)])

    def link(self, lid, left, right, relation, anchor=0):
        return make_link(link_id=lid, left_event_id=left, right_event_id=right,
                         relation=relation, evidence=self.anchors[anchor])

    def report(self, links):
        return validate_graph(self.root, new_graph(links), self.events)

    def test_verified_before(self):
        report = self.report([self.link('ab', 'A', 'B', 'BEFORE')])
        self.assertTrue(report['all_verified'])
        self.assertFalse(report['review_required'])
        self.assertFalse(report['results'][0]['canon_confirmed'])

    def test_after_normalizes_for_cycle(self):
        report = self.report([self.link('ab', 'A', 'B', 'BEFORE'),
                              self.link('ba', 'A', 'B', 'AFTER')])
        self.assertEqual(report['diagnostics'][0]['type'], 'ORDER_CYCLE')

    def test_three_event_cycle(self):
        report = self.report([self.link('ab', 'A', 'B', 'BEFORE'),
                              self.link('bc', 'B', 'C', 'BEFORE', 1),
                              self.link('ca', 'C', 'A', 'BEFORE', 2)])
        self.assertEqual(report['diagnostics'][0]['event_ids'], ['A', 'B', 'C'])

    def test_overlap_order_conflict(self):
        report = self.report([self.link('ab', 'A', 'B', 'OVERLAPS'),
                              self.link('ab2', 'A', 'B', 'BEFORE')])
        self.assertEqual(report['diagnostics'][0]['type'], 'ORDER_OVERLAP_CONFLICT')

    def test_unknown_not_conflict(self):
        report = self.report([self.link('ab', 'A', 'B', 'UNKNOWN'),
                              self.link('ab2', 'A', 'B', 'BEFORE')])
        self.assertFalse(report['review_required'])

    def test_no_transitive_promotion(self):
        report = self.report([self.link('ab', 'A', 'B', 'BEFORE'),
                              self.link('bc', 'B', 'C', 'BEFORE', 1)])
        self.assertEqual(report['link_count'], 2)
        self.assertFalse(report['review_required'])
        self.assertEqual(query(report, event_id='C')['result_count'], 1)

    def test_unrelated_anchor_rejected(self):
        link = self.link('ab', 'A', 'B', 'BEFORE', 2)
        with self.assertRaises(ValueError):
            self.report([link])

    def test_unknown_event_rejected(self):
        with self.assertRaises(ValueError):
            self.report([self.link('ax', 'A', 'X', 'BEFORE')])

    def test_duplicate_link_rejected(self):
        link = self.link('ab', 'A', 'B', 'BEFORE')
        with self.assertRaises(ValueError):
            self.report([link, link])

    def test_self_relation_rejected(self):
        with self.assertRaises(ValueError):
            self.link('aa', 'A', 'A', 'OVERLAPS')

    def test_canon_promotion_rejected(self):
        link = self.link('ab', 'A', 'B', 'BEFORE')
        link['canon_confirmed'] = True
        with self.assertRaises(ValueError):
            self.report([link])

    def test_source_change_reported(self):
        (self.root / 'S01E01.md').write_bytes(b'Event A changed.\nEvent B.\nEvent C.\n')
        report = self.report([self.link('ab', 'A', 'B', 'BEFORE')])
        self.assertFalse(report['all_verified'])
        self.assertEqual(report['results'][0]['evidence_status'], 'LINE_CHANGED')

    def test_query_filters(self):
        report = self.report([self.link('ab', 'A', 'B', 'BEFORE'),
                              self.link('bc', 'B', 'C', 'UNKNOWN', 1)])
        self.assertEqual(query(report, event_id='B')['result_count'], 2)
        self.assertEqual(query(report, relation='UNKNOWN')['result_count'], 1)

    def test_manuscript_read_only(self):
        path = self.root / 'S01E01.md'
        original = path.read_bytes()
        self.report([self.link('ab', 'A', 'B', 'BEFORE')])
        self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
