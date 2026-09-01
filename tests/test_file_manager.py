"""项目文件 1.4 与旧半径定义读取兼容测试。"""

import json
from pathlib import Path
import tempfile
import unittest

from core.file_manager import FileManager
from core.parameter_model import derive_planar_geometry


class FileManagerTests(unittest.TestCase):
    def test_v14_export_preserves_measurement_metadata_and_centerline_radius(self):
        tx = {
            "outer_radius": 45.0,
            "R_override": 0.75,
            "R_override_frequency": 6.78,
            "R_override_temperature_c": 25.0,
            "measured_srf": 30.0,
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "v14.mp"
            self.assertTrue(FileManager.export_project(tx, {}, {}, str(path)))
            loaded = FileManager.import_project(str(path))
        self.assertEqual(loaded["version"], "1.4")
        self.assertEqual(loaded["tx_coil"], tx)
        self.assertEqual(loaded["calculation_units"], "SI")
        self.assertEqual(
            loaded["planar_radius_definition"], "outermost_turn_centerline"
        )

    def test_v13_outer_edge_radius_is_migrated_without_geometry_change(self):
        old_data = {
            "version": "1.3",
            "tx_coil": {
                "coil_type": "spiral",
                "material": "PCB",
                "outer_radius": 45.0,
                "n": 10.0,
                "width": 1.1,
                "spacing": 1.0,
                "derived_geometry": {"outer_radius_mm": 45.0},
            },
            "rx_coil": {},
            "system": {},
            "calculation_snapshot_si": {"stale": True},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "v13.mp"
            path.write_text(json.dumps(old_data), encoding="utf-8")
            loaded = FileManager.import_project(str(path))
        self.assertAlmostEqual(loaded["tx_coil"]["outer_radius"], 44.45)
        geometry = derive_planar_geometry(
            loaded["tx_coil"]["outer_radius"], 10.0, 1.1, 1.0
        )
        self.assertAlmostEqual(geometry["outer_diameter_mm"], 90.0)
        self.assertAlmostEqual(geometry["inner_diameter_mm"], 45.8)
        self.assertNotIn("derived_geometry", loaded["tx_coil"])
        self.assertNotIn("calculation_snapshot_si", loaded)
        self.assertEqual(len(loaded["_migration_notes"]), 1)
        self.assertIn("实体几何保持不变", loaded["_migration_notes"][0]["zh"])

    def test_v11_file_remains_readable(self):
        old_data = {
            "version": "1.1",
            "tx_coil": {"R_override": 0.75},
            "rx_coil": {},
            "system": {},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "v07.mp"
            path.write_text(json.dumps(old_data), encoding="utf-8")
            loaded = FileManager.import_project(str(path))
        self.assertEqual(loaded["version"], "1.1")
        self.assertEqual(loaded["tx_coil"]["R_override"], 0.75)


if __name__ == "__main__":
    unittest.main()
