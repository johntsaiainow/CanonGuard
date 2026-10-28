"""RC2 runner utility tests; real corpus acceptance runs separately on baihu."""
import importlib.util
import hashlib
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('rc2_e2e', Path(__file__).resolve().parents[1] / 'rc2_e2e.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class RC2RunnerTests(unittest.TestCase):
    def test_digest(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'a.md'
            p.write_bytes(b'hello\n')
            self.assertEqual(module.digest(p), hashlib.sha256(b'hello\n').hexdigest())

    def test_inventory_excludes_symlinks(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'a.md').write_text('x')
            (root / 'link.md').symlink_to(root / 'a.md')
            result = module.inventory(root)
            self.assertEqual(len(result), 1)

    def test_inventory_detects_change(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            file = root / 'a.md'
            file.write_text('before')
            before = module.inventory(root)
            file.write_text('after')
            self.assertNotEqual(before, module.inventory(root))

    def test_run_cli_failure(self):
        with self.assertRaises(RuntimeError):
            module.run_cli(Path('/nonexistent/canonguard-cli.py'), [])


if __name__ == '__main__':
    unittest.main()
