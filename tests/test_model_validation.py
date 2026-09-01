"""公开验证误差说明的组合分流测试。"""

import unittest

from core.model_validation import (
    build_error_definition_warning,
    build_inductance_validation_warning,
    build_link_validation_warning,
    build_resistance_validation_warning,
    build_result_validation_warnings,
)


class ModelValidationWarningTests(unittest.TestCase):
    def planar(self, conductor="solid_round"):
        return {"geometry_type": "planar_circular", "conductor_type": conductor}

    def solenoid(self, conductor="solid_round"):
        return {"geometry_type": "solenoid_single_layer", "conductor_type": conductor}

    def test_round_planar_inductance_shows_measured_range(self):
        warning = build_inductance_validation_warning(self.planar(), "TX", "zh")
        self.assertIn("代入 Mohan", warning)
        self.assertIn("样本不参与计算", warning)
        self.assertIn("外部验证", warning)
        self.assertIn("-8.6%～+5.4%", warning)
        self.assertIn("不是当前尺寸的误差保证", warning)

    def test_pcb_does_not_borrow_round_wire_error_range(self):
        warning = build_inductance_validation_warning(
            self.planar("pcb_trace"), "RX", "zh"
        )
        self.assertIn("不提供无依据的百分比", warning)
        self.assertNotIn("-8.6%", warning)

    def test_solenoid_shows_lorenz_rosa_benchmark_range(self):
        warning = build_inductance_validation_warning(self.solenoid(), "TX", "zh")
        self.assertIn("代入 Lorenz/Nagaoka", warning)
        self.assertIn("公开样本不参与计算", warning)
        self.assertIn("+0.3%～+4.1%", warning)
        self.assertIn("少匝", warning)

    def test_planar_pair_shows_m_and_k_ranges(self):
        warning = build_link_validation_warning(self.planar(), self.planar(), "zh")
        self.assertIn("逐匝同轴圆环电磁模型", warning)
        self.assertIn("样本不参与计算", warning)
        self.assertIn("+9.1%", warning)
        self.assertIn("+21.2%", warning)
        self.assertIn("+17.2%", warning)

    def test_mixed_pair_states_error_is_unknown(self):
        warning = build_link_validation_warning(self.solenoid(), self.planar(), "zh")
        self.assertIn("平面—螺线管", warning)
        self.assertIn("工程误差仍未知", warning)

    def test_resistance_model_is_not_described_as_error_bound(self):
        warning = build_resistance_validation_warning(self.planar(), "TX", "zh")
        self.assertIn("代入交流电阻模型", warning)
        self.assertIn("样本不参与计算", warning)
        self.assertIn("Bessel", warning)
        self.assertIn("逐匝磁场", warning)
        self.assertIn("暂无可靠百分比", warning)

    def test_runtime_resistance_breakdown_is_not_duplicated_in_warning(self):
        warning = build_resistance_validation_warning(
            self.planar(),
            "TX",
            "zh",
            runtime={
                "resistance_details": {
                    "used_model": "SOLID_ROUND_BESSEL_TURN_FIELD_SI_V2",
                    "validation_level": "C",
                    "estimated_r_dc_ohm": 0.1,
                    "estimated_r_skin_ohm": 0.2,
                    "estimated_r_proximity_ohm": 0.3,
                    "estimated_r_ac_ohm": 0.5,
                }
            },
        )
        self.assertNotIn("Rdc=0.1", warning)
        self.assertNotIn("Rskin=0.2", warning)
        self.assertNotIn("Rprox=0.3", warning)
        self.assertNotIn("Rac=0.5", warning)
        self.assertIn("暂无可靠百分比", warning)

    def test_english_messages_are_available(self):
        warning = build_link_validation_warning(self.planar(), self.planar(), "en")
        self.assertIn("+9.1%", warning)
        self.assertIn("not be used as a universal correction factor", warning)

    def test_error_convention_says_samples_do_not_drive_results(self):
        warning_zh = build_error_definition_warning("zh")
        warning_en = build_error_definition_warning("en")
        self.assertIn("只用于评估偏差", warning_zh)
        self.assertIn("不参与计算、拟合或结果修正", warning_zh)
        self.assertIn("used only to assess error", warning_en)
        self.assertIn("do not participate in calculation", warning_en)

    def test_warnings_are_mapped_to_each_dependent_result(self):
        warnings = build_result_validation_warnings(
            self.planar(), self.solenoid(), "zh"
        )
        self.assertEqual(
            set(warnings),
            {"L1", "R1", "Q1", "L2", "R2", "Q2", "M", "k", "eta_max", "R_opt"},
        )
        self.assertTrue(any("Mohan" in item for item in warnings["L1"]))
        self.assertTrue(any("Lorenz/Nagaoka" in item for item in warnings["L2"]))
        self.assertTrue(any("TX 电阻/Q" in item for item in warnings["Q1"]))
        self.assertTrue(any("RX 电阻/Q" in item for item in warnings["Q2"]))
        self.assertTrue(any("平面—螺线管" in item for item in warnings["M"]))
        self.assertTrue(any("SS 补偿链路" in item for item in warnings["eta_max"]))

    def test_result_warning_mapping_has_no_duplicate_items(self):
        warnings = build_result_validation_warnings(
            self.planar(), self.planar(), "zh"
        )
        for items in warnings.values():
            self.assertEqual(len(items), len(set(items)))


if __name__ == "__main__":
    unittest.main()
