"""RC2-E2: episode-only source selection; synthetic fixtures only."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rc2_corpus_smoke import episode_samples, run


class EpisodeOnlyAcceptance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'incoming'
        self.root.mkdir()
        for season in (1, 2):
            directory = self.root / ('Season-%d' % season)
            directory.mkdir()
            for number in range(1, 4):
                (directory / ('S%dE%02d - 測試.md' % (season, number))).write_text(
                    '第一行\nSecond line\n', encoding='utf-8')
        planning = self.root / 'Season-1' / 'Planning'
        planning.mkdir()
        (planning / 'S1E75與E01同夜校對.md').write_text('planning', encoding='utf-8')
        (self.root / 'Season-2' / 'S2SP01 - 特別篇.md').write_text('special', encoding='utf-8')
        (self.root / 'Season-2' / 'S2Ex+1 - 終章.md').write_text('after', encoding='utf-8')

    def test_episode_only_excludes_planning_and_specials(self):
        selected, skipped, counts = episode_samples(self.root)
        self.assertEqual(len(selected), 6)
        self.assertEqual(counts, {'1': 3, '2': 3})
        self.assertTrue(all('/Planning/' not in p and 'SP' not in p for p, _ in selected))
        self.assertEqual(selected[0][1], 'S01E01')
        self.assertEqual(selected[-1][1], 'S02E03')

    def test_full_cli_and_integrity(self):
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        report = run(self.root, episode_only=True)
        self.assertEqual(report['rc2_status'], 'PASS')
        self.assertEqual(report['scope'], 'episode_evidence_only')
        self.assertEqual(report['sample_count'], 6)
        self.assertEqual(report['season_counts'], {'1': 3, '2': 3})
        self.assertTrue(report['sha256_unchanged'])
        self.assertFalse(report['canon_confirmed'])
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_insufficient_episodes_fail_closed(self):
        (self.root / 'Season-1' / 'S1E03 - 測試.md').unlink()
        with self.assertRaisesRegex(ValueError, 'insufficient eligible episodes'):
            episode_samples(self.root)

    def test_invalid_season_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'season directory missing'):
            episode_samples(self.root, seasons=(3,))

    def test_specials_are_not_regular_episodes(self):
        selected, _, counts = episode_samples(self.root, seasons=(2,), limit_per_season=2)
        self.assertEqual(counts, {'2': 2})
        self.assertTrue(all(key.startswith('S02E') for _, key in selected))


if __name__ == '__main__':
    unittest.main()
