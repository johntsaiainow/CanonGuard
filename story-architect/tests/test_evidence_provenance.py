import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evidence_provenance import verify_evidence, verify_report


def sha(data):
    return hashlib.sha256(data).hexdigest()


class EvidenceProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / 'S2E07.md'
        self.raw = b'Banshee \x80\r\nother\r\n'
        self.path.write_bytes(self.raw)
        self.e = {'source_path': 'S2E07.md', 'source_line': 1,
                  'source_sha256': sha(self.raw),
                  'source_line_sha256': sha(self.raw.splitlines()[0]),
                  'episode_key': 'S02E07', 'status_mention': 'OPERATIONAL_MENTION'}

    def test_verified_invalid_utf8_bytes(self):
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'VERIFIED')

    def test_other_line_changed(self):
        self.path.write_bytes(b'Banshee \x80\r\nchanged\r\n')
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'SOURCE_CHANGED')

    def test_evidence_line_changed(self):
        self.path.write_bytes(b'Banshee changed\r\nother\r\n')
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'LINE_CHANGED')

    def test_line_deleted(self):
        self.e['source_line'] = 3
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'LINE_CHANGED')

    def test_missing(self):
        self.path.unlink()
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'SOURCE_MISSING')

    def test_missing_digest(self):
        del self.e['source_line_sha256']
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'UNVERIFIABLE')

    def test_path_traversal(self):
        self.e['source_path'] = '../outside.md'
        self.assertEqual(verify_evidence(self.root, self.e)['reason'], 'UNSAFE_SOURCE_PATH')

    def test_symlink_rejected(self):
        link = self.root / 'link.md'
        link.symlink_to(self.path)
        self.e['source_path'] = 'link.md'
        self.assertEqual(verify_evidence(self.root, self.e)['status'], 'UNVERIFIABLE')

    def test_report_deduplicates(self):
        snapshot = {'version': '0.9.5', 'cases': [
            {'case_id': 'CASE-A', 'evidence': [self.e]},
            {'case_id': 'CASE-B', 'evidence': [self.e]}]}
        report = verify_report(self.root, snapshot)
        self.assertEqual(report['verification_count'], 1)
        self.assertEqual(report['verification'][0]['case_ids'], ['CASE-A', 'CASE-B'])
        self.assertTrue(report['all_verified'])
        self.assertFalse(report['canon_conflict_verified'])

    def test_deterministic_and_read_only(self):
        snapshot = {'version': '0.9.5', 'cases': [{'case_id': 'CASE-A', 'evidence': [self.e]}]}
        self.assertEqual(verify_report(self.root, snapshot), verify_report(self.root, snapshot))
        self.assertEqual(self.path.read_bytes(), self.raw)

    def test_reject_wrong_version(self):
        with self.assertRaises(ValueError):
            verify_report(self.root, {'version': '0.9.4', 'cases': []})


if __name__ == '__main__':
    unittest.main()
