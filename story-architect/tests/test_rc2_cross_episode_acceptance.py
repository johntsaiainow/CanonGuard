import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rc2_cross_episode_acceptance import run
from event_evidence import make_evidence, candidate, new_registry
from cross_episode_link import make_link, new_graph, validate_graph


class CrossEpisodeAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for season in (1, 2):
            d = self.root / f'Season-{season}'
            d.mkdir()
            (d / f'S{season}E01 - Fixture.md').write_text('# Fixture\n', encoding='utf-8')

    def fixtures(self):
        events = []
        for i in (1, 2):
            rel = f'Season-{i}/S{i}E01 - Fixture.md'
            events.append(candidate(self.root, event_id=f'e{i}', summary='fixture',
                                    evidence=make_evidence(self.root, rel, 1),
                                    evidence_kind='mention', episode_key=f'S0{i}E01'))
        a, b = events
        link = make_link(link_id='l1', left_event_id='e1', right_event_id='e2',
                         relation='RELATED_EVENT', left_evidence=a['evidence'][0],
                         right_evidence=b['evidence'][0])
        return new_registry(events), link

    def test_real_source_mechanics(self):
        result = run(self.root)
        self.assertEqual(result['rc2e3_status'], 'PASS')
        self.assertFalse(result['story_relation_asserted'])
        self.assertFalse(result['identity_confirmed'])
        self.assertEqual(result['cli_module_count'], 2)

    def test_same_episode_rejected(self):
        reg, link = self.fixtures()
        reg['events'][1]['episode_key'] = reg['events'][0]['episode_key']
        with self.assertRaisesRegex(ValueError, 'distinct episode keys'):
            validate_graph(self.root, new_graph([link]), reg)

    def test_canon_promotion_rejected(self):
        reg, link = self.fixtures()
        link['canon_confirmed'] = True
        with self.assertRaisesRegex(ValueError, 'cannot assert canon'):
            validate_graph(self.root, new_graph([link]), reg)

    def test_conflicting_candidates_require_review(self):
        reg, link = self.fixtures()
        other = dict(link, link_id='l2', relation='CONTRADICTORY_ACCOUNT')
        report = validate_graph(self.root, new_graph([link, other]), reg)
        self.assertTrue(report['review_required'])
        self.assertEqual(report['diagnostics'][0]['type'], 'MULTIPLE_RELATION_CANDIDATES')

    def test_changed_source_not_verified(self):
        reg, link = self.fixtures()
        (self.root / 'Season-2/S2E01 - Fixture.md').write_text('# Changed\n', encoding='utf-8')
        report = validate_graph(self.root, new_graph([link]), reg)
        self.assertFalse(report['all_verified'])
        self.assertFalse(report['results'][0]['verified'])

    def test_unknown_event_rejected(self):
        reg, link = self.fixtures()
        link['right_event_id'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'unknown event id'):
            validate_graph(self.root, new_graph([link]), reg)

    def test_missing_season_rejected(self):
        with self.assertRaises(ValueError):
            run(self.root, (1, 3))

    def test_same_season_rejected(self):
        with self.assertRaises(ValueError):
            run(self.root, (1, 1))


if __name__ == '__main__':
    unittest.main()
