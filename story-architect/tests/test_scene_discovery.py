import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scene_discovery import discover_scenes, build_index, read_source, sha256


class SceneDiscoveryTests(unittest.TestCase):

    def test_scenes_without_timestamps(self):
        text = """**INT. 柯家車庫 - 夜晚**

Carrie 正在檢查 Valkyrie。

**EXT. Walnut 社區街道 - 同時**

Natalica 收到 HESTIA 的警告。
"""

        scenes = discover_scenes(
            text,
            "S02E01",
            "Season-2/S2E01.md",
        )

        self.assertEqual(len(scenes), 2)
        self.assertFalse(scenes[0]["has_explicit_time"])
        self.assertFalse(scenes[1]["has_explicit_time"])

    def test_scene_with_time(self):
        text = "**INT. 辦公區 - 晚上 20:15 至 23:48**"

        scenes = discover_scenes(
            text,
            "S00E01",
            "Season-0/S0E01.md",
        )

        self.assertEqual(len(scenes), 1)
        self.assertEqual(
            scenes[0]["time_candidates"],
            ["20:15", "23:48"],
        )

    def test_markdown_heading(self):
        text = "### **INT. E-17 主控工位 - 清晨 06:10**"

        scenes = discover_scenes(
            text,
            "S00E03",
            "Season-0/S0E03.md",
        )

        self.assertEqual(len(scenes), 1)
        self.assertEqual(
            scenes[0]["location_raw"],
            "E-17 主控工位",
        )


    def test_v031_inventory_integration(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "Season-0" / "S0E01.md"
            source.parent.mkdir(parents=True)

            source.write_text(
                "**INT. 測試機庫 - 清晨 06:20**",
                encoding="utf-8",
            )

            inventory = {
                "schema_version": "0.3.1",
                "episodes": [{
                    "key": "S00E01",
                    "path": "Season-0/S0E01.md",
                    "season": 0,
                    "episode": 1,
                }],
            }

            result = build_index(root, inventory)

            self.assertEqual(
                result["summary"]["scenes_discovered"], 1
            )
            self.assertEqual(
                result["scenes"][0]["episode_key"], "S00E01"
            )
            self.assertEqual(
                result["summary"]["missing_sources"], 0
            )


    def test_repair_overlay_verified(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "original.md"
            repaired = root / "repaired.md"

            original = b"ACT I \\x80\\x94"
            fixed = "ACT I —".encode("utf-8")

            source.write_bytes(original)
            repaired.write_bytes(fixed)

            repairs = {
                "original.md": {
                    "original_sha256": sha256(original),
                    "repaired_sha256": sha256(fixed),
                    "repair_path": str(repaired),
                }
            }

            result = read_source(
                source, "original.md", repairs
            )

            self.assertEqual(result, "ACT I —")

    def test_repair_overlay_rejects_changed_source(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "original.md"
            repaired = root / "repaired.md"

            source.write_bytes(b"changed")
            repaired.write_text("repaired", encoding="utf-8")

            repairs = {
                "original.md": {
                    "original_sha256": sha256(b"original"),
                    "repaired_sha256": sha256(b"repaired"),
                    "repair_path": str(repaired),
                }
            }

            with self.assertRaises(ValueError):
                read_source(source, "original.md", repairs)


if __name__ == "__main__":
    unittest.main()
