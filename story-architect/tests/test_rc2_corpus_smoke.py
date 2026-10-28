"""RC2 smoke tests: no private manuscript fixtures."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rc2_corpus_smoke import run, sample, snapshot


class RC2CorpusSmoke(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'incoming'
        self.root.mkdir()

    def test_real_cli_and_unchanged_bytes(self):
        original = '第一季：軍舞會\nAnother line\n'.encode('utf-8')
        (self.root / 'S01E01.md').write_bytes(original)
        result = run(self.root)
        self.assertEqual(result['rc2_status'], 'PASS')
        self.assertTrue(result['sha256_unchanged'])
        self.assertFalse(result['canon_confirmed'])
        self.assertFalse(result['full_four_engine_validation'])
        self.assertEqual((self.root / 'S01E01.md').read_bytes(), original)
        self.assertEqual(result['samples'][0]['episode_key'], 'S01E01')

    def test_skip_non_utf8_and_empty(self):
        (self.root / 'bad.md').write_bytes(b'\xff\xfe')
        (self.root / 'empty.txt').write_bytes(b'')
        (self.root / 'valid.txt').write_text('ok\n', encoding='utf-8')
        selected, skipped = sample(self.root, 2)
        self.assertEqual(selected, [('valid.txt', None)])
        self.assertEqual(skipped['non_utf8'], 1)
        self.assertEqual(skipped['empty'], 1)

    def test_symlink_rejected(self):
        (self.root / 'original.md').write_text('hello', encoding='utf-8')
        (self.root / 'link.md').symlink_to(self.root / 'original.md')
        with self.assertRaisesRegex(ValueError, 'symlink'):
            snapshot(self.root)

    def test_no_eligible_source(self):
        (self.root / 'image.png').write_bytes(b'123')
        with self.assertRaisesRegex(ValueError, 'no eligible'):
            run(self.root)

    def test_limit_guard(self):
        with self.assertRaisesRegex(ValueError, 'sample limit'):
            run(self.root, 11)


if __name__ == '__main__':
    unittest.main()
