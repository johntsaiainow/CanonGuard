import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / 'scene_boundary_resolution.py'
spec = importlib.util.spec_from_file_location('scene_boundary_resolution', MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def candidate(cid='E-HSC-L10', start=10, end=20, next_heading=20, next_canonical=30):
    return {'candidate_id': cid, 'episode_key': 'E', 'source_path': 'x.md',
            'source_line': start, 'heading_raw': '### SCENE 1',
            'tentative_end_exclusive': end, 'next_heading_line': next_heading,
            'next_canonical_line': next_canonical, 'content_marker': 'INTERCUT'}


class BoundaryResolutionTests(unittest.TestCase):
    def test_heading_boundary_is_provisional(self):
        d = {'scene_candidates': [candidate()], 'heading_alignment_proposals': []}
        c = {'scenes': [{'scene_id': 'SC1', 'episode_key': 'E', 'source_path': 'x.md', 'source_line': 30}]}
        result = mod.resolve(d, c)
        self.assertEqual(result['boundary_candidates'][0]['boundary_relation'], 'ENDS_AT_NEXT_NUMBERED_HEADING')
        self.assertFalse(result['boundary_candidates'][0]['end_verified'])
        self.assertIsNone(result['boundary_candidates'][0]['canonical_scene_id'])
        self.assertFalse(result['policy']['automatic_canon_mutation'])

    def test_canonical_boundary_and_alignment(self):
        d = {'scene_candidates': [candidate(end=30, next_heading=None)],
             'heading_alignment_proposals': [{'candidate_id': 'E-HSC-L40', 'episode_key': 'E',
                                              'source_path': 'x.md', 'source_line': 40,
                                              'proposed_canonical_scene_id': 'SC2'}]}
        c = {'scenes': [{'scene_id': 'SC1', 'episode_key': 'E', 'source_path': 'x.md', 'source_line': 30},
                        {'scene_id': 'SC2', 'episode_key': 'E', 'source_path': 'x.md', 'source_line': 42}]}
        result = mod.resolve(d, c)
        self.assertEqual(result['boundary_candidates'][0]['boundary_relation'], 'ENDS_AT_EXISTING_CANONICAL_START')
        self.assertEqual(result['alignment_reviews'][0]['distance_lines'], 2)
        self.assertFalse(result['alignment_reviews'][0]['alignment_applied'])

    def test_reject_bad_boundary(self):
        d = {'scene_candidates': [candidate(end=15)], 'heading_alignment_proposals': []}
        with self.assertRaises(ValueError):
            mod.resolve(d, {'scenes': []})

    def test_open_end_review(self):
        d = {'scene_candidates': [candidate(end=None, next_heading=None, next_canonical=None)],
             'heading_alignment_proposals': []}
        result = mod.resolve(d, {'scenes': []})
        self.assertEqual(result['boundary_candidates'][0]['boundary_relation'], 'OPEN_ENDED_REVIEW')


if __name__ == '__main__':
    unittest.main()
