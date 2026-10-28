import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
from continuity_case_review import initialize, transition, _read_json


def sha(b):
    return hashlib.sha256(b).hexdigest()


class ReviewWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.incoming = self.root / 'incoming'
        self.incoming.mkdir()
        self.source = self.incoming / 'S2E07.md'
        self.raw = b'Banshee B-01 active\nOther line\n'
        self.source.write_bytes(self.raw)
        evidence = {'source_path': 'S2E07.md', 'source_line': 1,
                    'source_sha256': sha(self.raw),
                    'source_line_sha256': sha(self.raw.splitlines()[0]),
                    'episode_key': 'S02E07', 'status_mention': 'OPERATIONAL_MENTION'}
        self.snapshot = self.root / 'snapshot.json'
        self.snapshot.write_text(json.dumps({'version': '0.9.5', 'cases': [
            {'case_id': 'CASE-A', 'evidence': [evidence]}]}), encoding='utf-8')
        self.ledger = self.root / 'ledger.json'
        initialize(self.snapshot, self.ledger)

    def change(self, state, **kwargs):
        return transition(self.ledger, case_id='CASE-A', state=state,
                          actor='Editor', note='Reviewed evidence',
                          incoming=self.incoming, **kwargs)

    def test_init_open_and_separate(self):
        data = _read_json(self.ledger)
        self.assertEqual(data['cases']['CASE-A']['status'], 'OPEN')
        self.assertEqual(data['revision'], 0)
        self.assertFalse(data['automatic_canon_mutation'])

    def test_happy_path_resolution(self):
        self.change('UNDER_REVIEW')
        result = self.change('RESOLVED', disposition='MANUSCRIPT_REVISION_NEEDED')
        self.assertEqual(result['revision'], 2)
        self.assertFalse(result['canon_registry_modified'])
        case = _read_json(self.ledger)['cases']['CASE-A']
        self.assertEqual(case['status'], 'RESOLVED')
        self.assertEqual(len(case['events']), 2)
        self.assertTrue(case['events'][-1]['provenance_verified_at_transition'])
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_no_direct_resolution(self):
        with self.assertRaisesRegex(ValueError, 'invalid transition'):
            self.change('RESOLVED', disposition='NO_CONFLICT')

    def test_no_resolution_without_disposition(self):
        self.change('UNDER_REVIEW')
        with self.assertRaisesRegex(ValueError, 'disposition'):
            self.change('RESOLVED')

    def test_changed_source_blocks_resolution(self):
        self.change('UNDER_REVIEW')
        self.source.write_bytes(b'changed\nOther line\n')
        with self.assertRaisesRegex(ValueError, 'not fully VERIFIED'):
            self.change('RESOLVED', disposition='NO_CONFLICT')
        self.assertEqual(_read_json(self.ledger)['revision'], 1)

    def test_other_line_changed_blocks_resolution(self):
        self.change('UNDER_REVIEW')
        self.source.write_bytes(b'Banshee B-01 active\nmodified\n')
        with self.assertRaisesRegex(ValueError, 'not fully VERIFIED'):
            self.change('RESOLVED', disposition='NO_CONFLICT')

    def test_deferred_reopened(self):
        self.change('DEFERRED')
        self.change('OPEN')
        self.assertEqual(_read_json(self.ledger)['cases']['CASE-A']['status'], 'OPEN')

    def test_resolved_reopen_clears_disposition(self):
        self.change('UNDER_REVIEW')
        self.change('RESOLVED', disposition='NO_CONFLICT')
        self.change('UNDER_REVIEW')
        self.assertIsNone(_read_json(self.ledger)['cases']['CASE-A']['disposition'])

    def test_requires_actor_note(self):
        with self.assertRaisesRegex(ValueError, 'actor'):
            transition(self.ledger, case_id='CASE-A', state='DEFERRED',
                       actor='', note='note', incoming=self.incoming)

    def test_revision_conflict(self):
        with self.assertRaisesRegex(ValueError, 'revision mismatch'):
            self.change('DEFERRED', expected_revision=7)

    def test_snapshot_mutation_rejected(self):
        self.snapshot.write_text(self.snapshot.read_text() + '\n')
        with self.assertRaisesRegex(ValueError, 'snapshot changed'):
            self.change('DEFERRED')

    def test_exclusive_init(self):
        with self.assertRaises(FileExistsError):
            initialize(self.snapshot, self.ledger)

    def test_ledger_is_read_only_for_show(self):
        original = self.ledger.read_bytes()
        self.assertEqual(_read_json(self.ledger)['revision'], 0)
        self.assertEqual(self.ledger.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
