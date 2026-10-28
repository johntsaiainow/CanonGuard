import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_index import index_file, index_corpus, write_index


class SceneIndexTests(unittest.TestCase):
    def test_unicode_and_exact_segment_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'incoming'
            root.mkdir()
            p = root / 'episode.md'
            raw = '# 第一幕\nCarrie 出現。\n## 第二幕\nORSIRIS 回答。\n'.encode()
            p.write_bytes(raw)
            result = index_file(root, p)
            self.assertEqual(len(result['segments']), 2)
            self.assertEqual(result['segments'][0]['start_line'], 1)
            self.assertEqual(result['segments'][0]['end_line'], 2)
            self.assertEqual(result['segments'][0]['segment_sha256'], hashlib.sha256(b''.join(raw.splitlines(keepends=True)[:2])).hexdigest())
            self.assertTrue(all(s['boundary_status'] == 'AMBIGUOUS' for s in result['segments']))
            self.assertEqual(p.read_bytes(), raw)

    def test_output_protection_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'incoming'
            root.mkdir()
            (root / 'a.md').write_text('hello', encoding='utf-8')
            with self.assertRaises(ValueError):
                write_index(root, root / 'report.json')
            out = Path(tmp) / 'report.json'
            write_index(root, out)
            with self.assertRaises(FileExistsError):
                write_index(root, out)

    def test_symlink_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'incoming'
            root.mkdir()
            external = Path(tmp) / 'external.md'
            external.write_text('private')
            (root / 'link.md').symlink_to(external)
            self.assertEqual(index_corpus(root)['files'], [])


if __name__ == '__main__':
    unittest.main()
