import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unified_story_query import query


class UnifiedStoryQueryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'Season-2').mkdir()
        data = 'Banshee 已出擊。\n'.encode()
        (self.root / 'Season-2' / 'S2E07.md').write_bytes(data)
        item = {'episode_key': 'S02E07', 'source_path': 'Season-2/S2E07.md',
                'source_line': 1, 'source_text': 'Banshee 已出擊。',
                'status_mention': 'OPERATIONAL_MENTION',
                'source_sha256': hashlib.sha256(data).hexdigest(),
                'source_line_sha256': hashlib.sha256(data.splitlines()[0]).hexdigest()}
        self.snapshot = {'version': '0.9.5', 'cases': [
            {'case_id': 'CC-CONT-TEST', 'subject': 'Banshee',
             'review_status': 'REVIEW_REQUIRED', 'evidence': [item]}]}

    def test_verified(self):
        result = query(self.snapshot, self.root, subject='Banshee')
        self.assertEqual(result['cases'][0]['evidence'][0]['provenance_status'], 'VERIFIED')
        self.assertFalse(result['canon_conflict_verified'])

    def test_filters(self):
        self.assertEqual(query(self.snapshot, self.root, episode='S02E06')['matched_case_count'], 0)
        self.assertEqual(query(self.snapshot, self.root, text='已出擊')['matched_evidence_count'], 1)
        self.assertEqual(query(self.snapshot, self.root, case_id='OTHER')['matched_case_count'], 0)

    def test_source_changed(self):
        (self.root / 'Season-2' / 'S2E07.md').write_text('Banshee 已出擊。\n其他文字\n')
        status = query(self.snapshot, self.root)['cases'][0]['evidence'][0]['provenance_status']
        self.assertEqual(status, 'SOURCE_CHANGED')

    def test_invalid_snapshot(self):
        with self.assertRaises(ValueError):
            query({'version': '0.9.4'}, self.root)

    def test_read_only(self):
        before = (self.root / 'Season-2' / 'S2E07.md').read_bytes()
        query(self.snapshot, self.root)
        self.assertEqual(before, (self.root / 'Season-2' / 'S2E07.md').read_bytes())

    def test_limit(self):
        result = query(self.snapshot, self.root, limit=1)
        self.assertEqual(result['returned_evidence_count'], 1)
        with self.assertRaises(ValueError):
            query(self.snapshot, self.root, limit=0)


if __name__ == '__main__':
    unittest.main()
