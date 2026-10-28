import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from narrative_federation import query


class SchemaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'Season-1').mkdir()
        (self.root / 'Season-1/S1E01.md').write_text('Title\n## 前言\nCarrie Ko 走進來\n## 第一章\n柯嘉莉 出發\n', encoding='utf-8')
        self.rel = 'Season-1/S1E01.md'
        self.registry = {'characters': [{'character_id': 'CC-CHR-001', 'canonical_name': 'Carrie Ko', 'aliases': ['Carrie Ko', '柯嘉莉', 'Carrie']}]}
        self.structure = {'nodes': [dict(node_id='p', episode_key='S01E01', source_path=self.rel, source_line=2, node_type='PROLOGUE', heading_raw='## 前言'), dict(node_id='c', episode_key='S01E01', source_path=self.rel, source_line=4, node_type='CHAPTER', heading_raw='## 第一章')]}
        self.chronology = {'episodes': [{'episode_key': 'S01E01', 'source_path': self.rel, 'story_date_status': 'unverified', 'evidence': [{'line': 1, 'type': 'DATE', 'value': '2025-03-14', 'verified': False, 'context_type': 'NARRATIVE_REFERENCE'}]}]}

    def run_query(self, **kwargs):
        return query(self.root, character='Carrie', registry=self.registry, structural=self.structure, chronology=self.chronology, **kwargs)['results']

    def test_alias_and_character_id(self):
        rows = self.run_query()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['character']['character_id'], 'CC-CHR-001')
        self.assertFalse(rows[0]['character']['identity_verified'])
        self.assertIn('柯嘉莉', rows[1]['character']['matched_aliases'])

    def test_heading_intervals(self):
        rows = self.run_query()
        self.assertEqual(rows[0]['structure']['node_id'], 'p')
        self.assertEqual(rows[0]['structure']['range_end_exclusive'], 4)
        self.assertEqual(rows[1]['structure']['node_id'], 'c')

    def test_no_scene_not_invented(self):
        self.assertEqual(self.run_query()[0]['scene']['status'], 'NO_SCENE_NODE')

    def test_chronology_document_reference_not_attributed(self):
        row = self.run_query()[0]
        self.assertEqual(row['chronology']['document_date_reference_count'], 1)
        self.assertEqual(row['chronology']['same_line_evidence'], [])
        self.assertFalse(row['chronology']['date_attribution_verified'])

    def test_scene_nearest_only(self):
        graph = {'nodes': [dict(node_id='s1', node_kind='CANONICAL_SCENE', episode_key='S01E01', source_path=self.rel, source_line=2)]}
        row = self.run_query(scene_graph=graph)[0]
        self.assertEqual(row['scene']['node_id'], 's1')
        self.assertFalse(row['scene']['containment_verified'])

    def test_unrelated_episode_nodes_excluded(self):
        self.structure['nodes'].append(dict(node_id='wrong', episode_key='S01E02', source_path=self.rel, source_line=3, node_type='CHAPTER'))
        self.assertEqual(self.run_query()[0]['structure']['node_id'], 'p')

    def test_no_index_graceful(self):
        row = query(self.root, text='Carrie')['results'][0]
        self.assertIsNone(row['structure'])
        self.assertEqual(row['scene']['status'], 'NO_SCENE_NODE')


if __name__ == '__main__':
    unittest.main()
