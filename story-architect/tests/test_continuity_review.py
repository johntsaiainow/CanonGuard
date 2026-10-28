import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuity_review import extract_episode, review

class ContinuityReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'S2E07.md').write_text('Banshee B-01 俯衝。\n', encoding='utf-8')
        (self.root / 'S2E08.md').write_text('Banshee 目前還沒出廠。\n', encoding='utf-8')
        (self.root / 'S2SP01.md').write_text('Banshee 起飛。\n', encoding='utf-8')

    def test_episode_names(self):
        self.assertEqual(extract_episode('S2E07 - name'), 'S02E07')
        self.assertEqual(extract_episode('S02E08 - name'), 'S02E08')
        self.assertIsNone(extract_episode('S2SP01'))

    def test_cross_document_candidate(self):
        result = review(self.root)
        self.assertEqual(result['candidate_count'], 1)
        self.assertEqual(result['evidence_count'], 2)
        self.assertFalse(result['candidates'][0]['canon_conflict_verified'])
        self.assertFalse(result['candidates'][0]['story_order_verified'])

    def test_read_only(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        review(self.root)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_invalid_utf8_diagnostic(self):
        (self.root / 'S2E05.md').write_bytes(b'Banshee \x80\n')
        result = review(self.root)
        self.assertTrue(any(d['issue'] == 'INVALID_UTF8' for d in result['diagnostics']))

    def test_no_false_pair_same_document(self):
        (self.root / 'S2E07.md').write_text('Banshee 目前還沒出廠。\nBanshee B-01 俯衝。\n', encoding='utf-8')
        (self.root / 'S2E08.md').write_text('Nothing relevant.\n', encoding='utf-8')
        self.assertEqual(review(self.root)['candidate_count'], 0)

if __name__ == '__main__':
    unittest.main()
