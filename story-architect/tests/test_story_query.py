import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / 'story_query.py'
spec = importlib.util.spec_from_file_location('story_query', MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'one.md').write_text('SCENE 1\nCarrie arrives\nTomorrow is planned\nSCENE 2\nORSIRIS responds\n', encoding='utf-8')
        self.graph = {'nodes': [
            {'node_id': 'A', 'node_kind': 'CANONICAL_SCENE', 'episode_key': 'S01E01',
             'source_path': 'one.md', 'source_line': 1, 'canonical_scene_id': 'A'},
            {'node_id': 'candidate:B', 'node_kind': 'SCENE_CANDIDATE',
             'episode_key': 'S01E01', 'source_path': 'one.md', 'source_line': 4,
             'canonical_scene_id': None, 'review_required': True}]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_literal_and_source(self):
        d = mod.query(self.graph, self.root, character='carrie')
        self.assertEqual(d['result_count'], 1)
        self.assertEqual(d['results'][0]['excerpts'][0]['line'], 2)
        self.assertFalse(d['policy']['literal_match_is_character_identity'])

    def test_candidate_opt_in(self):
        self.assertEqual(mod.query(self.graph, self.root, character='ORSIRIS')['result_count'], 0)
        d = mod.query(self.graph, self.root, character='ORSIRIS', include_candidates=True)
        self.assertEqual(d['results'][0]['node_kind'], 'SCENE_CANDIDATE')

    def test_date_mention_not_scene_date(self):
        evidence = {'episodes': [{'source_path': 'one.md', 'evidence': [
            {'type': 'DATE', 'line': 3, 'value': '2025-03-25', 'context': 'Tomorrow is planned'}]}]}
        d = mod.query(self.graph, self.root, date='2025-03-25', chronology=evidence)
        self.assertEqual(d['result_count'], 1)
        self.assertFalse(d['results'][0]['date_is_scene_date'])

    def test_episode_filter(self):
        self.assertEqual(mod.query(self.graph, self.root, episode='S02E01')['result_count'], 0)

    def test_traversal_rejected(self):
        self.graph['nodes'][0]['source_path'] = '../escape.md'
        with self.assertRaises(ValueError):
            mod.query(self.graph, self.root, episode='S01E01')

    def test_no_implicit_query(self):
        with self.assertRaises(ValueError):
            mod.query(self.graph, self.root)


if __name__ == '__main__':
    unittest.main()
