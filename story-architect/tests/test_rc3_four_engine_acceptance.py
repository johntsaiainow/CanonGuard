"""RC3 four-engine acceptance regression, using only synthetic corpus text."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rc3_four_engine_acceptance import run


class RC3FourEngineAcceptance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'incoming'
        for season in (1, 2):
            directory = self.root / f'Season-{season}'
            directory.mkdir(parents=True)
            (directory / f'S{season}E01 - Fixture.md').write_text('Synthetic fixture only\n', encoding='utf-8')
        (self.root / 'Season-1' / 'Planning').mkdir()
        (self.root / 'Season-1' / 'Planning' / 'S1E99 notes.md').write_text('Ignore me\n')

    def test_four_engine_cli_verified(self):
        result = run(self.root)
        self.assertEqual(result['rc3_status'], 'PASS')
        self.assertEqual(result['cli_module_count'], 4)
        self.assertTrue(result['full_four_engine_validation'])
        self.assertFalse(result['real_narrative_relationships_validated'])

    def test_only_episodes_selected(self):
        result = run(self.root)
        self.assertEqual([r['episode_key'] for r in result['episode_samples']], ['S01E01', 'S02E01'])

    def test_no_promotion_or_merge(self):
        result = run(self.root)
        for key in ('canon_confirmed', 'identity_confirmed', 'merge_performed', 'story_relation_asserted'):
            self.assertFalse(result[key])

    def test_corpus_unchanged(self):
        path = self.root / 'Season-1' / 'S1E01 - Fixture.md'
        before = path.read_bytes()
        self.assertTrue(run(self.root)['sha256_unchanged'])
        self.assertEqual(path.read_bytes(), before)

    def test_missing_season_rejected(self):
        with self.assertRaises(ValueError):
            run(self.root, (1, 3))

    def test_same_season_rejected(self):
        with self.assertRaises(ValueError):
            run(self.root, (1, 1))

    def test_source_symlink_rejected(self):
        (self.root / 'Season-1' / 'symlink.md').symlink_to('S1E01 - Fixture.md')
        with self.assertRaises(ValueError):
            run(self.root)


if __name__ == '__main__':
    unittest.main()
