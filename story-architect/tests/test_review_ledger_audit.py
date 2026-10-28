"""V0.9.8 ledger audit regression tests."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from review_ledger_audit import migrate, verify, transition_audited, verify_structure


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.snapshot = self.root / 'snapshot.json'
        self.snapshot.write_text(json.dumps({'version': '0.9.5', 'cases': [{'case_id': 'CC-1'}]}))
        import hashlib
        source = self.snapshot.read_bytes()
        self.old = self.root / 'old.json'
        self.old.write_text(json.dumps({
            'version': '0.9.7', 'read_only_manuscripts': True,
            'automatic_canon_mutation': False, 'snapshot_path': str(self.snapshot),
            'snapshot_sha256': hashlib.sha256(source).hexdigest(), 'revision': 1,
            'cases': {'CC-1': {'status': 'UNDER_REVIEW', 'disposition': None,
                               'events': [{'sequence': 1, 'at_utc': '2026-10-28T00:00:00+00:00',
                                           'actor': 'Reviewer', 'from': 'OPEN',
                                           'to': 'UNDER_REVIEW', 'note': 'Review',
                                           'disposition': None,
                                           'provenance_verified_at_transition': False}]}}}))
        self.ledger = self.root / 'v098.json'
        self.anchor = self.root / 'anchor.json'

    def migrate(self):
        return migrate(self.old, self.ledger, self.anchor)

    def test_migration_and_verify(self):
        self.assertEqual(self.migrate()['audit_entries'], 1)
        self.assertEqual(verify(self.ledger, self.anchor)['status'], 'AUDIT_INTEGRITY_VERIFIED')
        self.assertEqual(json.loads(self.old.read_text())['version'], '0.9.7')

    def test_no_overwrite(self):
        self.migrate()
        with self.assertRaises(FileExistsError):
            self.migrate()

    def test_event_tamper(self):
        self.migrate()
        ledger = json.loads(self.ledger.read_text())
        ledger['cases']['CC-1']['events'][0]['note'] = 'forged'
        self.ledger.write_text(json.dumps(ledger))
        self.assertEqual(verify(self.ledger, self.anchor)['status'], 'AUDIT_INTEGRITY_FAILED')

    def test_audit_hash_tamper(self):
        self.migrate()
        ledger = json.loads(self.ledger.read_text())
        ledger['audit']['entries'][0]['event_hash'] = '0'*64
        self.ledger.write_text(json.dumps(ledger))
        self.assertEqual(verify(self.ledger, self.anchor)['status'], 'AUDIT_INTEGRITY_FAILED')

    def test_anchor_tamper(self):
        self.migrate()
        anchor = json.loads(self.anchor.read_text())
        anchor['head_hash'] = 'f'*64
        self.anchor.write_text(json.dumps(anchor))
        self.assertEqual(verify(self.ledger, self.anchor)['status'], 'AUDIT_INTEGRITY_FAILED')

    def test_snapshot_tamper(self):
        self.migrate()
        self.snapshot.write_text('{"version":"0.9.5","cases":[]}')
        self.assertEqual(verify(self.ledger, self.anchor)['status'], 'AUDIT_INTEGRITY_FAILED')

    def test_transition(self):
        self.migrate()
        result = transition_audited(self.ledger, self.anchor, case_id='CC-1',
                                    state='DEFERRED', actor='Reviewer', note='Wait',
                                    incoming=self.root, expected_revision=1)
        self.assertEqual(result['revision'], 2)
        self.assertEqual(verify(self.ledger, self.anchor)['audit_entries'], 2)

    def test_revision_guard(self):
        self.migrate()
        with self.assertRaisesRegex(ValueError, 'revision mismatch'):
            transition_audited(self.ledger, self.anchor, case_id='CC-1',
                               state='DEFERRED', actor='Reviewer', note='Wait',
                               incoming=self.root, expected_revision=0)

    def test_invalid_transition(self):
        self.migrate()
        with self.assertRaisesRegex(ValueError, 'explicit disposition'):
            transition_audited(self.ledger, self.anchor, case_id='CC-1',
                               state='RESOLVED', actor='Reviewer', note='Done',
                               incoming=self.root, expected_revision=1)

    def test_reject_corrupt_before_write(self):
        self.migrate()
        self.anchor.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'AUDIT_INTEGRITY_FAILED'):
            transition_audited(self.ledger, self.anchor, case_id='CC-1',
                               state='DEFERRED', actor='Reviewer', note='Wait',
                               incoming=self.root, expected_revision=1)


if __name__ == '__main__':
    unittest.main()
