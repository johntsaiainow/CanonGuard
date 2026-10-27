import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from episode_resolver import scan

class EpisodeResolverTests(unittest.TestCase):
    def test_seasons_duplicates_and_unclassified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            samples = {
                'Season-1/S1E01-Opening.md': '# Opening\n2025-03-21',
                'Season-1/EP01-Alternate.md': '# Alternate',
                'Season-2/E05-Finale.md': '# Finale',
                'Season--1/E02-Prologue.md': '# Prologue',
                'Season-3/notes.md': '# Notes',
                'Characters/CC-CHR-001.md': '# Carrie',
            }
            for name, content in samples.items():
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding='utf-8')
            report = scan(root)
            self.assertEqual(report['summary']['episode_files'], 4)
            self.assertEqual(report['summary']['unclassified_in_season_dirs'], 1)
            self.assertEqual(report['summary']['duplicate_episode_keys'], 1)
            self.assertIn('S01E01', report['duplicate_keys'])
            self.assertEqual(next(e for e in report['episodes'] if e['key'] == 'S01E01')['story_date'], None)

if __name__ == '__main__':
    unittest.main(verbosity=2)
