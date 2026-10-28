import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from source_integrity import load_source, audit
from continuity_review import review
from continuity_integrity import review_with_integrity

class SourceIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.invalid = self.root / 'S2E05.md'
        self.raw = b'\xef\xbb\xbfBanshee \x80 \xe6\x9c\xaa\xe5\x87\xba\xe5\xbb\xa0\r\nBanshee \xe9\xa7\x95\xe9\xa7\x9b\xe8\x89\x99\r\n'
        self.invalid.write_bytes(self.raw)
        (self.root / 'S2E08.md').write_text('Banshee 尚未出廠。\n', encoding='utf-8')

    def test_hash_and_escapes(self):
        source = load_source(self.invalid)
        self.assertEqual(source['source_sha256'], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(source['invalid_line_numbers'], [1])
        self.assertIn('\\x80', source['lines'][0]['text'])
        self.assertEqual(source['lines'][0]['raw_sha256'], hashlib.sha256(self.raw.splitlines()[0]).hexdigest())

    def test_read_only(self):
        before = self.invalid.read_bytes()
        load_source(self.invalid)
        audit(self.root)
        review_with_integrity(self.root)
        self.assertEqual(before, self.invalid.read_bytes())

    def test_legacy_behavior_preserved(self):
        result = review(self.root)
        self.assertTrue(any(d['issue'] == 'INVALID_UTF8' for d in result['diagnostics']))

    def test_recovery_and_evidence_provenance(self):
        result = review_with_integrity(self.root)
        self.assertEqual(result['version'], '0.9.5')
        self.assertEqual(result['recovered_source_count'], 1)
        self.assertEqual(result['coverage_status'], 'SCANNED_WITH_RECOVERY')
        self.assertTrue(any(e['source_sha256'] == hashlib.sha256(self.raw).hexdigest()
                            for case in result['cases'] for e in case['evidence']))
        self.assertTrue(all(not case['canon_conflict_verified'] for case in result['cases']))

    def test_invalid_byte_not_interpreted(self):
        source = load_source(self.invalid)
        self.assertTrue(source['lines'][0]['encoding_valid'] is False)
        self.assertTrue(source['lines'][1]['encoding_valid'])

    def test_deterministic(self):
        self.assertEqual(review_with_integrity(self.root), review_with_integrity(self.root))

if __name__ == '__main__':
    unittest.main()
