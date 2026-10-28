import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import rc1_preflight

class RC1PreflightTests(unittest.TestCase):
    def test_missing_repo_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(rc1_preflight.inspect(pathlib.Path(d))['passed'])

    def test_git_repo_with_missing_modules_fails(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['git', 'init', '-q', d], check=True)
            report = rc1_preflight.inspect(pathlib.Path(d))
            self.assertFalse(report['checks']['required_modules_present'])

    def test_module_list_contains_cli(self):
        self.assertIn('story_intelligence.py', rc1_preflight.MODULES)

    def test_inspection_is_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            subprocess.run(['git', 'init', '-q', d], check=True)
            f = root / 'sentinel.txt'
            f.write_text('untouched', encoding='utf-8')
            rc1_preflight.inspect(root)
            self.assertEqual(f.read_text(encoding='utf-8'), 'untouched')

if __name__ == '__main__':
    unittest.main()
