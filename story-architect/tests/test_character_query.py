"""V0.8 Character Identity & Alias Resolution regression tests."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import character_query


class CharacterQueryTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.incoming = self.root / "incoming"
        self.incoming.mkdir()

        self.source = "Season-1/S1E99.md"
        path = self.incoming / self.source
        path.parent.mkdir(parents=True)

        self.lines = [
            "# S1E99",
            "## 第一章",
            "Carrie Ko 和柯嘉莉抵達基地。",
            "嘉莉檢查裝備。",
            "Carrier 系統正常。",
            "ORSIRIS 啟動。",
            "OSIRIS 是另一個拼寫。",
            "## 第二章",
            "Natalica 和娜塔莉卡出發。",
            "HESTIA 留在家中。",
        ]
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")

        self.graph = {"nodes": []}
        self.structural = {
            "nodes": [
                {
                    "node_id": f"n{i}",
                    "node_type": typ,
                    "episode_key": "S01E99",
                    "source_path": self.source,
                    "source_line": line,
                    "heading_raw": heading,
                }
                for i, (typ, line, heading) in enumerate([
                    ("DOCUMENT_TITLE", 1, "# S1E99"),
                    ("CHAPTER", 2, "## 第一章"),
                    ("CHAPTER", 8, "## 第二章"),
                ])
            ]
        }

        self.registry = self.root / "characters.json"
        self.registry.write_text(json.dumps({
            "characters": [
                {
                    "character_id": "CC-CHR-001",
                    "canonical_name": "Carrie Ko",
                    "aliases": [
                        "Carrie Ko", "柯嘉莉", "嘉莉", "Carrie"
                    ],
                },
                {
                    "character_id": "CC-CHR-002",
                    "canonical_name": "Natalica",
                    "aliases": ["Natalica", "娜塔莉卡"],
                },
                {
                    "character_id": "CC-AI-001",
                    "canonical_name": "ORSIRIS",
                    "aliases": ["ORSIRIS"],
                },
                {
                    "character_id": "CC-AI-002",
                    "canonical_name": "HESTIA",
                    "aliases": ["HESTIA"],
                },
            ]
        }, ensure_ascii=False), encoding="utf-8")

    def search(self, character):
        return character_query.search(
            self.graph,
            self.incoming,
            self.registry,
            character=character,
            episode="S01E99",
            structural=self.structural,
            limit=100,
        )

    @staticmethod
    def hit_lines(result):
        return {
            hit["line"]
            for section in result["results"]
            for hit in section["excerpts"]
        }

    def test_chinese_and_english_aliases(self):
        result = self.search("Carrie")
        self.assertEqual(result["query"]["character_id"], "CC-CHR-001")
        self.assertEqual(self.hit_lines(result), {3, 4})

    def test_carrier_not_carrie(self):
        self.assertNotIn(5, self.hit_lines(self.search("Carrie")))

    def test_orsiris_not_osiris(self):
        self.assertEqual(self.hit_lines(self.search("ORSIRIS")), {6})

    def test_unknown_character_rejected(self):
        with self.assertRaises(ValueError):
            self.search("Unknown Person")

    def test_duplicate_character_id_rejected(self):
        data = json.loads(self.registry.read_text())
        data["characters"].append(copy.deepcopy(data["characters"][0]))
        self.registry.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            character_query.load_registry(self.registry)

    def test_cross_character_alias_collision_rejected(self):
        data = json.loads(self.registry.read_text())
        data["characters"][1]["aliases"].append("Carrie")
        self.registry.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            character_query.load_registry(self.registry)

    def test_document_section_not_canonical(self):
        result = self.search("Carrie")
        for section in result["results"]:
            self.assertEqual(section["node_kind"], "DOCUMENT_SECTION")
            self.assertIsNone(section["canonical_scene_id"])
            self.assertFalse(section["date_is_scene_date"])
            self.assertFalse(section["identity_verified_in_context"])

    def test_chapter_boundaries_do_not_overlap(self):
        carrie = self.search("Carrie")
        natalica = self.search("Natalica")
        self.assertEqual(self.hit_lines(carrie), {3, 4})
        self.assertEqual(self.hit_lines(natalica), {9})

    def test_queries_are_read_only(self):
        paths = [self.incoming / self.source, self.registry]
        before = {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths
        }
        self.search("Carrie")
        self.search("ORSIRIS")
        after = {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths
        }
        self.assertEqual(before, after)

    def test_alias_matches_do_not_prove_identity(self):
        result = self.search("Carrie")
        self.assertFalse(
            result["policy"]["alias_match_proves_contextual_identity"]
        )
        for section in result["results"]:
            self.assertEqual(
                section["identity_resolution"], "CURATED_ALIAS_MATCH"
            )
            self.assertFalse(section["identity_verified_in_context"])


if __name__ == "__main__":
    unittest.main()
