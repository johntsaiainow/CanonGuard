import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release_gate import validate_report, EXPECTED_CHECKS


def valid_report():
    return {'version': '1.0-rc2-e2e', 'read_only': True,
            'summary': {'PASS': 9, 'FAIL': 0, 'SKIP': 0},
            'checks': [{'name': n, 'status': 'PASS', 'detail': {'files_checked': 232} if n == 'READ_ONLY_SOURCE_AND_INDEX_INTEGRITY' else {}}
                       for n in sorted(EXPECTED_CHECKS)]}


class ReleaseGateTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_report(valid_report()), [])

    def test_missing_check(self):
        r = valid_report(); r['checks'].pop()
        self.assertTrue(validate_report(r))

    def test_tamper_skip(self):
        r = valid_report(); r['checks'][0]['status'] = 'SKIP'
        self.assertTrue(validate_report(r))

    def test_not_read_only(self):
        r = valid_report(); r['read_only'] = False
        self.assertTrue(validate_report(r))

    def test_duplicate(self):
        r = valid_report(); r['checks'][1]['name'] = r['checks'][0]['name']
        self.assertTrue(validate_report(r))


if __name__ == '__main__':
    unittest.main()
