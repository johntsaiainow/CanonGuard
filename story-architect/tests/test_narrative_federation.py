import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from narrative_federation import query, registry_aliases


class NarrativeFederationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'Season-1').mkdir()
        self.path = self.root / 'Season-1/S1E01.md'
        self.data = '第一章\nCarrie 在門口。\n嘉莉看見 ORSIRIS。\n'.encode()
        self.path.write_bytes(self.data)
        self.registry = {'characters': [{'id': 'CC-CHR-001', 'name': 'Carrie Ko', 'aliases': ['Carrie', '嘉莉']}]}

    def test_character(self):
        r = query(self.root, character='Carrie', registry=self.registry, episode='S01E01')
        self.assertEqual(r['matched_lines'], 2)
        self.assertFalse(r['results'][0]['character_identity_verified'])

    def test_exact_episode(self):
        self.assertEqual(query(self.root, text='Carrie', episode='S01E02')['matched_lines'], 0)

    def test_hashes(self):
        item = query(self.root, text='Carrie')['results'][0]
        self.assertEqual(item['source_sha256'], hashlib.sha256(self.data).hexdigest())
        self.assertEqual(item['source_line_sha256'], hashlib.sha256(self.data.splitlines()[1]).hexdigest())

    def test_index_markers_not_verified(self):
        rel = 'Season-1/S1E01.md'
        structure = {'nodes': [{'node_id': 'ch1', 'source_path': rel, 'source_line': 1, 'node_type': 'CHAPTER'}]}
        graph = {'nodes': [{'node_id': 'scene1', 'source_path': rel, 'source_line': 1, 'node_kind': 'CANONICAL_SCENE'}]}
        item = query(self.root, text='Carrie', structural=structure, scene_graph=graph)['results'][0]
        self.assertEqual(item['structural_marker']['relation'], 'NEAREST_PRECEDING_UNVERIFIED')
        self.assertEqual(item['scene_marker']['node_id'], 'scene1')

    def test_chronology_same_line(self):
        chronology = {'episodes': [{'episode_key': 'S01E01', 'evidence': [{'line': 2, 'type': 'TIME', 'value': '09:00', 'verified': False}]}]}
        item = query(self.root, text='Carrie', chronology=chronology)['results'][0]
        self.assertFalse(item['chronology_evidence_same_line'][0]['verified'])

    def test_invalid_bytes(self):
        self.path.write_bytes(b'Carrie\xff\n')
        item = query(self.root, text='Carrie')['results'][0]
        self.assertFalse(item['encoding_valid'])
        self.assertIn('\\xFF', item['source_text'])

    def test_limit(self):
        result = query(self.root, text='嘉莉', limit=1)
        self.assertFalse(result['truncated'])
        with self.assertRaises(ValueError):
            query(self.root, text='Carrie', limit=0)

    def test_missing_registry(self):
        with self.assertRaises(ValueError):
            query(self.root, character='Carrie')

    def test_ambiguous_alias(self):
        reg = {'characters': [{'name': 'Carrie'}, {'name': 'Carrie'}]}
        with self.assertRaises(ValueError):
            registry_aliases(reg, 'Carrie')

    def test_read_only(self):
        query(self.root, text='Carrie')
        self.assertEqual(self.path.read_bytes(), self.data)

    def test_symlink_skipped(self):
        (self.root / 'Season-1/S1E02.md').symlink_to(self.path)
        self.assertEqual(query(self.root, text='Carrie')['scanned_files'], 1)


if __name__ == '__main__':
    unittest.main()
