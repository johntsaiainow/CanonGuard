import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuity_review import review
from continuity_consolidation import consolidate


class ContinuityConsolidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'S02E06.md').write_text('Banshee 相位系統正常。\nBanshee 駕駛艙啟動。\n', encoding='utf-8')
        (self.root / 'S02E07.md').write_text('Banshee 殘骸。\n', encoding='utf-8')
        (self.root / 'S02E08.md').write_text('Banshee 尚未出廠。\nBanshee 仍在研發。\n', encoding='utf-8')

    def run_review(self):
        return consolidate(review(self.root))

    def test_pairs_consolidated(self):
        result = self.run_review()
        self.assertEqual(result['case_count'], 1)
        self.assertEqual(result['original_candidate_count'], 6)
        self.assertEqual(result['cases'][0]['evidence_count'], 5)
        self.assertEqual(result['cases'][0]['document_count'], 3)

    def test_preserves_source_lines(self):
        case = self.run_review()['cases'][0]
        self.assertTrue(any(e['source_path'] == 'S02E08.md' and e['source_line'] == 1 for e in case['evidence']))
        self.assertTrue(any(e['source_path'] == 'S02E06.md' and e['source_line'] == 2 for e in case['evidence']))

    def test_read_only_and_deterministic(self):
        before = {p.name: p.read_bytes() for p in self.root.glob('*.md')}
        first, second = self.run_review(), self.run_review()
        self.assertEqual(first, second)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.glob('*.md')})
        self.assertFalse(first['cases'][0]['canon_conflict_verified'])
        self.assertFalse(first['cases'][0]['story_order_verified'])

    def test_invalid_utf8_reported(self):
        (self.root / 'S02E05.md').write_bytes(b'Banshee \x80 invalid')
        result = self.run_review()
        self.assertEqual(result['coverage_status'], 'INCOMPLETE')
        self.assertTrue(any(d['issue'] == 'INVALID_UTF8' for d in result['diagnostics']))

    def test_no_contrast_no_case(self):
        (self.root / 'S02E08.md').unlink()
        result = self.run_review()
        self.assertEqual(result['case_count'], 0)

    def test_reject_wrong_version(self):
        with self.assertRaises(ValueError):
            consolidate({'version': '0.9.2'})


if __name__ == '__main__':
    unittest.main()
