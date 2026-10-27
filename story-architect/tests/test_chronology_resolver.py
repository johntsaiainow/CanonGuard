import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chronology_resolver import extract_evidence, scan


class ChronologyResolverTests(unittest.TestCase):

    def test_extract_date_and_time(self):
        text = (
            "# Episode\n"
            "2025-03-21 21:30 Military Ball\n"
            "2025/03/22 00:15 After midnight\n"
        )

        evidence = extract_evidence(text)

        self.assertEqual(len(evidence), 4)
        self.assertEqual(
            [e["type"] for e in evidence],
            ["DATE", "TIME", "DATE", "TIME"],
        )
        self.assertEqual(evidence[0]["line"], 2)
        self.assertEqual(evidence[0]["value"], "2025-03-21")
        self.assertFalse(evidence[0]["verified"])

    def test_scan_keeps_story_date_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "Season-1/S1E01.md"
            path.parent.mkdir(parents=True)
            path.write_text(
                "# Opening\n2025-03-21 21:30\n",
                encoding="utf-8",
            )

            inventory = {
                "episodes": [{
                    "key": "S01E01",
                    "path": "Season-1/S1E01.md",
                }]
            }

            report = scan(root, inventory)

            self.assertEqual(
                report["summary"]["episodes_scanned"], 1
            )
            self.assertEqual(
                report["summary"]["date_mentions"], 1
            )
            self.assertEqual(
                report["summary"]["time_mentions"], 1
            )
            self.assertIsNone(
                report["episodes"][0]["story_date"]
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
