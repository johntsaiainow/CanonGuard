import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
from story_architect import build_parser, main, run


class UnifiedCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'Season-1').mkdir()
        (self.root / 'Season-2').mkdir()
        self.rel = 'Season-1/S1E01.md'
        (self.root / self.rel).write_text('## 第一章\nCarrie Ko 出場\n柯嘉莉 行動\n', encoding='utf-8')
        self.registry = self.root / 'registry.json'
        self.registry.write_text(json.dumps({'characters': [{'character_id': 'CC-CHR-001', 'canonical_name': 'Carrie Ko', 'aliases': ['Carrie Ko', '柯嘉莉', 'Carrie']}]}), encoding='utf-8')
        self.structure = self.root / 'structural.json'
        self.structure.write_text(json.dumps({'nodes': [{'node_id': 'chapter', 'source_path': self.rel, 'episode_key': 'S01E01', 'source_line': 1, 'node_type': 'CHAPTER', 'heading_raw': '## 第一章'}]}), encoding='utf-8')
        data = 'Banshee 出擊\n'.encode('utf-8')
        (self.root / 'Season-2/S2E07.md').write_bytes(data)
        evidence = {'episode_key': 'S02E07', 'source_path': 'Season-2/S2E07.md', 'source_line': 1, 'source_text': 'Banshee 出擊', 'source_sha256': hashlib.sha256(data).hexdigest(), 'source_line_sha256': hashlib.sha256(data.splitlines()[0]).hexdigest()}
        self.snapshot = self.root / 'snapshot.json'
        self.snapshot.write_text(json.dumps({'version': '0.9.5', 'cases': [{'case_id': 'CC-TEST', 'subject': 'Banshee', 'review_status': 'REVIEW_REQUIRED', 'evidence': [evidence]}]}), encoding='utf-8')

    def parse(self, *args):
        return build_parser().parse_args(list(args))

    def test_narrative_character_and_structure(self):
        result = run(self.parse('query', '--incoming', str(self.root), '--episode', 'S01E01', '--character', 'Carrie', '--registry', str(self.registry), '--structural-index', str(self.structure)))
        self.assertEqual(result['mode'], 'narrative')
        self.assertEqual(result['matched_lines'], 2)
        self.assertEqual(result['results'][0]['character']['character_id'], 'CC-CHR-001')
        self.assertEqual(result['results'][0]['structure']['node_id'], 'chapter')
        self.assertFalse(result['results'][0]['character']['identity_verified'])

    def test_narrative_text_only(self):
        result = run(self.parse('query', '--incoming', str(self.root), '--text', '出場'))
        self.assertEqual(result['matched_lines'], 1)
        self.assertEqual(result['results'][0]['scene']['status'], 'NO_SCENE_NODE')

    def test_continuity_provenance(self):
        result = run(self.parse('continuity', '--incoming', str(self.root), '--snapshot', str(self.snapshot), '--subject', 'Banshee'))
        self.assertEqual(result['mode'], 'continuity')
        self.assertEqual(result['cases'][0]['evidence'][0]['provenance_status'], 'VERIFIED')
        self.assertFalse(result['canon_conflict_verified'])

    def test_missing_query_filter_rejected(self):
        with self.assertRaisesRegex(ValueError, 'requires --text or --character'):
            run(self.parse('query', '--incoming', str(self.root)))

    def test_ledger_pair_required(self):
        with self.assertRaisesRegex(ValueError, 'together'):
            run(self.parse('continuity', '--incoming', str(self.root), '--snapshot', str(self.snapshot), '--ledger', 'missing.json'))

    def test_snapshot_mismatch_rejected_before_ledger_verify(self):
        ledger = self.root / 'ledger.json'
        ledger.write_text(json.dumps({'snapshot_sha256': 'bad'}))
        with self.assertRaisesRegex(ValueError, 'snapshot does not match'):
            run(self.parse('continuity', '--incoming', str(self.root), '--snapshot', str(self.snapshot), '--ledger', str(ledger), '--anchor', 'missing.json'))

    def test_cli_json_output(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(['query', '--incoming', str(self.root), '--text', '出場'])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())['mode'], 'narrative')

    def test_cli_error_no_json_stdout(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(['query', '--incoming', str(self.root)])
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), '')
        self.assertIn('CanonGuard query error', err.getvalue())

    def test_read_only(self):
        before = (self.root / self.rel).read_bytes()
        run(self.parse('query', '--incoming', str(self.root), '--text', 'Carrie'))
        self.assertEqual(before, (self.root / self.rel).read_bytes())


if __name__ == '__main__':
    unittest.main()
