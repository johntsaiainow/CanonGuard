import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_evidence import make_evidence, candidate, new_registry
from cross_episode_link import make_link, new_graph, validate_graph, query


class CrossEpisodeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'S01E01.md').write_bytes(b'Ballroom collapses.\n')
        (self.root / 'S01E30.md').write_bytes(b'The collapse seen from elsewhere.\n')
        self.a = make_evidence(self.root, 'S01E01.md', 1)
        self.b = make_evidence(self.root, 'S01E30.md', 1)
        self.left = candidate(self.root, event_id='evt-a', summary='First account',
                              evidence=self.a, evidence_kind='depicted_event',
                              episode_key='S01E01')
        self.right = candidate(self.root, event_id='evt-b', summary='Second account',
                               evidence=self.b, evidence_kind='depicted_event',
                               episode_key='S01E30')
        self.events = new_registry([self.left, self.right])

    def link(self, **changes):
        args = dict(link_id='link-1', left_event_id='evt-a', right_event_id='evt-b',
                    relation='SAME_EVENT_CANDIDATE', left_evidence=self.a,
                    right_evidence=self.b)
        args.update(changes)
        return make_link(**args)

    def test_verified_two_anchors(self):
        report = validate_graph(self.root, new_graph([self.link()]), self.events)
        self.assertTrue(report['all_verified'])
        self.assertFalse(report['results'][0]['identity_confirmed'])
        self.assertFalse(report['results'][0]['merge_performed'])

    def test_all_relations_remain_candidates(self):
        for relation in ('SAME_EVENT_CANDIDATE', 'RELATED_EVENT', 'CONTRADICTORY_ACCOUNT'):
            with self.subTest(relation=relation):
                row = validate_graph(self.root, new_graph([self.link(relation=relation)]), self.events)['results'][0]
                self.assertFalse(row['canon_confirmed'])
                self.assertEqual(row['status'], 'candidate')

    def test_same_episode_rejected(self):
        self.right['episode_key'] = 'S01E01'
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([self.link()]), self.events)

    def test_missing_episode_rejected(self):
        self.right['episode_key'] = None
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([self.link()]), self.events)

    def test_unknown_event_rejected(self):
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([self.link(right_event_id='missing')]), self.events)

    def test_self_link_rejected(self):
        with self.assertRaises(ValueError):
            self.link(right_event_id='evt-a')

    def test_wrong_side_anchor_rejected(self):
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([self.link(left_evidence=self.b)]), self.events)

    def test_stale_source_detected(self):
        (self.root / 'S01E30.md').write_bytes(b'Different account.\n')
        report = validate_graph(self.root, new_graph([self.link()]), self.events)
        self.assertFalse(report['all_verified'])
        self.assertEqual(report['results'][0]['right_evidence_status'], 'LINE_CHANGED')

    def test_duplicate_link_rejected(self):
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([self.link(), self.link()]), self.events)

    def test_canon_promotion_rejected(self):
        link = self.link()
        link['canon_confirmed'] = True
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([link]), self.events)

    def test_identity_promotion_rejected(self):
        link = self.link()
        link['identity_confirmed'] = True
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([link]), self.events)

    def test_merge_promotion_rejected(self):
        link = self.link()
        link['merge_performed'] = True
        with self.assertRaises(ValueError):
            validate_graph(self.root, new_graph([link]), self.events)

    def test_conflicting_candidates_are_diagnostic_only(self):
        other = self.link(link_id='link-2', relation='RELATED_EVENT')
        report = validate_graph(self.root, new_graph([self.link(), other]), self.events)
        self.assertTrue(report['review_required'])
        self.assertEqual(report['diagnostics'][0]['type'], 'MULTIPLE_RELATION_CANDIDATES')
        self.assertTrue(report['all_verified'])

    def test_query_filters_both_sides(self):
        report = validate_graph(self.root, new_graph([self.link()]), self.events)
        self.assertEqual(query(report, event_id='evt-b')['result_count'], 1)
        self.assertEqual(query(report, episode_key='S01E30')['result_count'], 1)
        self.assertEqual(query(report, relation='RELATED_EVENT')['result_count'], 0)

    def test_input_graph_not_mutated(self):
        link = self.link()
        graph = new_graph([link])
        link['relation'] = 'RELATED_EVENT'
        validate_graph(self.root, graph, self.events)
        self.assertEqual(graph['links'][0]['relation'], 'SAME_EVENT_CANDIDATE')

    def test_source_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            make_evidence(self.root, '../outside.md', 1)


if __name__ == '__main__':
    unittest.main()
