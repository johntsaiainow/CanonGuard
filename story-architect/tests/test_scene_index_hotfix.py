import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_index import index_file, index_corpus, write_index


class SceneIndexHotfixTests(unittest.TestCase):
    def test_invalid_utf8_isolated_and_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'incoming'
            root.mkdir()
            bad = root / 'bad.md'
            data = b'# ACT I \xe2\x80\x94 \x80\x94 title\n'
            bad.write_bytes(data)
            (root / 'good.md').write_text('# Scene\nHello\n', encoding='utf-8')
            result = index_corpus(root)
            self.assertEqual(len(result['files']), 2)
            files = {f['source_path']: f for f in result['files']}
            self.assertEqual(files['bad.md']['status'], 'UNSUPPORTED_ENCODING')
            self.assertEqual(files['bad.md']['decode_error']['byte_offset'], 12)
            self.assertEqual(files['bad.md']['source_sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(files['bad.md']['segments'], [])
            self.assertEqual(files['good.md']['status'], 'INDEXED')
            self.assertEqual(len(files['good.md']['segments']), 1)
            self.assertEqual(bad.read_bytes(), data)

    def test_only_cr_lf_are_line_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'incoming'
            root.mkdir()
            p = root / 'lines.md'
            data = '# One\nBody\vMore\n## Two\r\nEnd\r'.encode()
            p.write_bytes(data)
            result = index_file(root, p)
            self.assertEqual(result['line_count'], 4)
            self.assertEqual([(s['start_line'], s['end_line']) for s in result['segments']], [(1, 2), (3, 4)])
            self.assertEqual(result['source_sha256'], hashlib.sha256(data).hexdigest())

    def test_mixed_good_bad_report_and_output_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'incoming'
            root.mkdir()
            (root / 'bad.md').write_bytes(b'\xff')
            (root / 'good.md').write_text('# Good\n', encoding='utf-8')
            output = Path(tmp) / 'report.json'
            report = write_index(root, output)
            self.assertEqual({f['status'] for f in report['files']}, {'INDEXED', 'UNSUPPORTED_ENCODING'})
            with self.assertRaises(FileExistsError):
                write_index(root, output)
            with self.assertRaises(ValueError):
                write_index(root, root / 'bad-report.json')
