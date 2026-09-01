"""V0.9 公开实测电阻点回归：记录已知偏差，不用样本修正公式。"""

import json
import unittest
from pathlib import Path

from core.calculator import CoilCalculator
from core.parameter_model import validate_and_convert_coil


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "validation"
    / "data"
    / "resistance_reference_cases.json"
)


class ResistanceReferenceCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    def test_reference_file_uses_si_and_has_traceable_sources(self):
        self.assertEqual(self.data["unit_system"], "SI")
        self.assertEqual(len(self.data["cases"]), 4)
        for source in self.data["sources"].values():
            self.assertTrue(source["url"].startswith("https://doi.org/"))

    def test_current_model_reproduces_recorded_outputs_and_known_underestimate(self):
        for case in self.data["cases"]:
            with self.subTest(case_id=case["case_id"]):
                converted = validate_and_convert_coil(case["coil_display_inputs"])
                self.assertTrue(converted.valid, converted.issues)
                result = CoilCalculator.calculate_resistance_si(
                    converted.si_params, case["frequency_hz"]
                )
                self.assertAlmostEqual(
                    result.r_ac_ohm,
                    case["expected_v09_model_r_ac_ohm"],
                    places=10,
                )
                # 目前 4 个公开点均证明模型低估；这是明示的已知限制。
                self.assertLess(result.r_ac_ohm, case["measured_r_ac_ohm"])


if __name__ == "__main__":
    unittest.main()
