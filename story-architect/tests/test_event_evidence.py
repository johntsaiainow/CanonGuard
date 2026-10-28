import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_evidence import make_evidence, candidate, new_registry, validate_registry


class EventEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'S01E01.md').write_bytes(b'Opening\nA device activates.\n')

    def test_verified_candidate(self):
        evidence = make_evidence(self.root, 'S01E01.md', 2)
        event = candidate(self.root, event_id='evt-1', summary='Device activation',
                          evidence=evidence, evidence_kind='depicted_event')
        self.assertFalse(event['canon_confirmed'])
        result = validate_registry(self.root, new_registry([event]))
        self.assertTrue(result['all_verified'])

    def test_changed_line_is_detected(self):
        evidence = make_evidence(self.root, 'S01E01.md', 2)
        event = candidate(self.root, event_id='evt-1', summary='Device activation',
                          evidence=evidence, evidence_kind='mention')
        (self.root / 'S01E01.md').write_bytes(b'Opening\nDevice removed.\n')
        result = validate_registry(self.root, new_registry([event]))
        self.assertEqual(result['results'][0]['evidence_statuses'], ['LINE_CHANGED'])

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            make_evidence(self.root, '../other.md', 1)

    def test_duplicate_event_id_rejected(self):
        evidence = make_evidence(self.root, 'S01E01.md', 2)
        event = candidate(self.root, event_id='evt-1', summary='Test',
                          evidence=evidence, evidence_kind='assertion')
        with self.assertRaises(ValueError):
            validate_registry(self.root, new_registry([event, event]))

    def test_canon_claim_rejected(self):
        evidence = make_evidence(self.root, 'S01E01.md', 2)
        event = candidate(self.root, event_id='evt-1', summary='Test',
                          evidence=evidence, evidence_kind='inference')
        event['canon_confirmed'] = True
        with self.assertRaises(ValueError):
            validate_registry(self.root, new_registry([event]))


if __name__ == '__main__':
    unittest.main()
