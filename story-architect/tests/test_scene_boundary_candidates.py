import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent / 'scene_boundary_candidates.py'
spec = importlib.util.spec_from_file_location('scene_boundary_candidates', MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class DiscoveryTests(unittest.TestCase):
    def test_categories_and_no_promotion(self):
        with tempfile.TemporaryDirectory() as tmp:
            incoming = Path(tmp)
            (incoming / 'a.md').write_text('### SCENE 1\nINTERCUT — A / B\ntext\n', encoding='utf-8')
            (incoming / 'b.md').write_text('### SCENE 2\n\nINT. HOME\n', encoding='utf-8')
            (incoming / 'c.md').write_text('### SCENE 3\nA speaks\n', encoding='utf-8')
            canonical = {'scenes': [{'episode_key': 'S00E02', 'source_path': 'b.md', 'source_line': 3, 'scene_id': 'S00E02-SC001'}, {'episode_key': 'S00E03', 'source_path': 'c.md', 'source_line': 10, 'scene_id': 'S00E03-SC001'}]}
            structural = {'nodes': [{'episode_key': 'S00E01', 'source_path': 'a.md', 'source_line': 1, 'heading_raw': '### SCENE 1'}, {'episode_key': 'S00E02', 'source_path': 'b.md', 'source_line': 1, 'heading_raw': '### SCENE 2'}, {'episode_key': 'S00E03', 'source_path': 'c.md', 'source_line': 1, 'heading_raw': '### SCENE 3'}]}
            out = mod.discover(canonical, structural, incoming)
            self.assertEqual(out['summary']['uncovered'], 3)
            self.assertEqual(out['summary']['scene_candidates'], 2)
            self.assertEqual(out['summary']['alignment_proposals'], 1)
            self.assertEqual(out['scene_candidates'][0]['candidate_type'], 'INTERCUT')
            self.assertTrue(all(c['canonical_scene_id'] is None for c in out['scene_candidates']))
            self.assertFalse(out['policy']['overlay_applied'])

    def test_adjacent_not_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            canonical = {'scenes': [{'episode_key': 'S01E01', 'source_path': 'a.md', 'source_line': 2, 'scene_id': 'S01E01-SC001'}]}
            structural = {'nodes': [{'episode_key': 'S01E01', 'source_path': 'a.md', 'source_line': 1, 'heading_raw': '### SCENE 1'}]}
            out = mod.discover(canonical, structural, Path(tmp))
            self.assertEqual(out['summary']['adjacent'], 1)
            self.assertEqual(out['summary']['uncovered'], 0)

if __name__ == '__main__':
    unittest.main()
