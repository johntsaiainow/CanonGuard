import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unified_scene_graph import build

class UnifiedGraphTests(unittest.TestCase):
    def fixture(self):
        scenes = [{'scene_id': f'E-SC{i:03}', 'episode_key': 'E', 'source_path': 'a.md', 'source_line': i * 10} for i in range(1, 862)]
        edges = [{'edge_type': 'DOCUMENT_NEXT', 'from': scenes[i]['scene_id'], 'to': scenes[i+1]['scene_id']} for i in range(860)]
        # 76 additional canonical nodes, intentionally no edges
        scenes += [{'scene_id': f'F-SC{i:03}', 'episode_key': 'F', 'source_path': 'b.md', 'source_line': i * 10} for i in range(1, 77)]
        candidates = [{'candidate_id': f'C{i}', 'episode_key': 'C', 'source_path': 'c.md', 'start_line': i * 10,
                       'end_line_exclusive_proposed': (i+1)*10, 'boundary_relation': 'ENDS_AT_NEXT_NUMBERED_HEADING',
                       'content_marker': 'NARRATIVE_OR_OTHER', 'canonical_scene_id': None, 'review_required': True} for i in range(1, 199)]
        alignments = [{'candidate_id': f'A{i}', 'proposed_canonical_scene_id': 'E-SC001', 'source_path': 'a.md',
                       'heading_line': i, 'relation': 'NEARBY_START_UNVERIFIED'} for i in range(24)]
        return {'scenes': scenes}, {'edges': edges}, {'policy': {'automatic_canon_mutation': False},
                                                 'boundary_candidates': candidates, 'alignment_reviews': alignments}

    def test_counts_and_original_edges(self):
        canon, graph, boundary = self.fixture()
        result = build(canon, graph, boundary)
        self.assertEqual(result['summary']['total_nodes'], 1135)
        self.assertEqual(result['summary']['canonical_document_next_preserved'], 860)
        self.assertEqual(result['edges'][:860], graph['edges'])
        self.assertEqual(result['summary']['overlay_alignment_edges'], 24)

    def test_real_v050_edge_schema(self):
        canon, graph, boundary = self.fixture()
        graph['scene_ids'] = [s['scene_id'] for s in canon['scenes']]
        graph['edges'] = [
            {'edge_id': f'edge-{i}', 'source_scene_id': edge['from'],
             'target_scene_id': edge['to'], 'relation': 'DOCUMENT_NEXT',
             'evidence': {'basis': 'SOURCE_LINE_ORDER'}, 'verified': True}
            for i, edge in enumerate(graph['edges'])
        ]
        result = build(canon, graph, boundary)
        self.assertEqual(result['summary']['canonical_document_next_preserved'], 860)
        self.assertEqual(result['edges'][:860], graph['edges'])

    def test_rejects_graph_scene_id_mismatch(self):
        canon, graph, boundary = self.fixture()
        graph['scene_ids'] = ['unexpected-scene']
        with self.assertRaises(ValueError):
            build(canon, graph, boundary)

    def test_no_promotion(self):
        canon, graph, boundary = self.fixture()
        result = build(canon, graph, boundary)
        self.assertTrue(all(n['canonical_scene_id'] is None for n in result['nodes'] if n['node_kind'] == 'SCENE_CANDIDATE'))
        self.assertFalse(result['policy']['automatic_story_chronology'])

    def test_rejects_promotion(self):
        canon, graph, boundary = self.fixture()
        boundary['boundary_candidates'][0]['canonical_scene_id'] = 'E-SC001'
        with self.assertRaises(ValueError):
            build(canon, graph, boundary)

    def test_rejects_missing_graph_edges(self):
        canon, graph, boundary = self.fixture()
        with self.assertRaises(ValueError):
            build(canon, {}, boundary)

if __name__ == '__main__':
    unittest.main()
