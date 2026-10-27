import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from entity_resolver import extract_id


class TestEntityID(unittest.TestCase):

    def test_standard(self):
        self.assertEqual(
            extract_id("CC-CHR-001-Carrie-Ko.md"),
            "CC-CHR-001",
        )

    def test_legacy_filename(self):
        self.assertEqual(
            extract_id("cc-chr-001combat-cinderella.md"),
            "CC-CHR-001",
        )

    def test_shadow_cub(self):
        self.assertEqual(
            extract_id("cc-chr-002shadow-cub.md"),
            "CC-CHR-002",
        )

    def test_neris_a(self):
        self.assertEqual(
            extract_id("CC-CHR-008A-Neris-A.md"),
            "CC-CHR-008A",
        )

    def test_neris_d(self):
        self.assertEqual(
            extract_id("CC-CHR-008D-Neris-D.md"),
            "CC-CHR-008D",
        )

    def test_equipment(self):
        self.assertEqual(
            extract_id("CC-EQP-0001-Aether-Gear-RAV4.md"),
            "CC-EQP-0001",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
