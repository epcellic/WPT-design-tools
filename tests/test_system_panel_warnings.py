"""结果行黄色误差提示按钮测试。"""

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QLabel

from core.language import Language
from gui.system_panel import SystemPanel


class SystemPanelWarningButtonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        Language.current = "zh"
        self.panel = SystemPanel()

    def tearDown(self):
        self.panel.close()
        self.panel.deleteLater()
        self.app.processEvents()

    def test_warning_button_only_shows_for_result_with_warning(self):
        self.panel.update_results(
            {
                "L1": 10e-6,
                "R1": 0.5,
                "result_warnings": {"L1": ["L1外部验证说明"]},
            }
        )

        self.assertFalse(self.panel.result_warning_buttons["L1"].isHidden())
        self.assertTrue(self.panel.result_warning_buttons["R1"].isHidden())
        self.assertEqual(
            self.panel.result_warning_buttons["L1"].objectName(),
            "resultWarningButton",
        )
        self.assertIn("L1外部验证说明", self.panel.result_warning_texts["L1"])

    def test_clearing_results_hides_all_warning_buttons(self):
        self.panel.update_results(
            {"M": 1e-6, "result_warnings": {"M": "互感验证说明"}}
        )
        self.assertFalse(self.panel.result_warning_buttons["M"].isHidden())

        self.panel.update_results({})

        self.assertTrue(
            all(button.isHidden() for button in self.panel.result_warning_buttons.values())
        )
        self.assertEqual(self.panel.result_warning_texts, {})

    def test_sanity_note_moves_to_yellow_warning_button(self):
        self.panel.update_results({"Q1": 10.0})

        self.assertFalse(self.panel.result_warning_buttons["Q1"].isHidden())
        self.assertIn("品质因数较低", self.panel.result_warning_texts["Q1"])

    def test_suppressed_result_still_shows_its_warning_button(self):
        self.panel.update_results(
            {"Q1": None, "result_warnings": {"Q1": ["工作频率过于接近自谐振频率"]}}
        )

        self.assertEqual(self.panel.result_labels["Q1"].text(), "--")
        self.assertFalse(self.panel.result_warning_buttons["Q1"].isHidden())
        self.assertIn("自谐振频率", self.panel.result_warning_texts["Q1"])

    def test_fixed_info_buttons_remain_and_bottom_warning_box_is_removed(self):
        self.assertEqual(set(self.panel.result_info_buttons), set(self.panel.result_labels))
        self.assertTrue(
            all(not button.isHidden() for button in self.panel.result_info_buttons.values())
        )
        self.assertIsNone(self.panel.findChild(QLabel, "modelWarning"))

    def test_resistance_row_shows_source_and_enables_details(self):
        self.panel.update_results(
            {
                "R1": 0.75,
                "tx_resistance_details": {
                    "used_value_ohm": 0.75,
                    "used_source": "measured",
                    "validation_level": "MEASURED",
                    "estimated_model": "SOLID_ROUND_BESSEL_TURN_FIELD_SI_V2",
                },
            }
        )

        self.assertEqual(self.panel.result_source_labels["R1"].text(), "实测")
        self.assertFalse(self.panel.result_source_labels["R1"].isHidden())
        self.assertTrue(self.panel.result_detail_buttons["R1"].isEnabled())

    def test_resistance_details_can_format_model_and_measurement_snapshot(self):
        self.panel.update_results(
            {
                "R1": 0.75,
                "tx_resistance_details": {
                    "used_value_ohm": 0.75,
                    "used_source": "measured",
                    "validation_level": "MEASURED",
                    "estimated_model": "SOLID_ROUND_BESSEL_TURN_FIELD_SI_V2",
                    "estimated_validation_level": "C",
                    "estimated_r_dc_ohm": 0.1,
                    "estimated_r_skin_ohm": 0.2,
                    "estimated_r_proximity_ohm": 0.3,
                    "estimated_r_ac_ohm": 0.5,
                    "skin_factor": 2.0,
                    "proximity_factor": 2.5,
                    "total_length_m": 1.2,
                    "conductor_temperature_k": 293.15,
                    "measured_value_ohm": 0.75,
                    "measurement_frequency_hz": 6.78e6,
                    "measurement_temperature_k": 293.15,
                    "assumptions": ("圆导体",),
                    "model_warning": "C 级估算",
                },
            }
        )
        with patch("gui.system_panel.ResistanceDetailsDialog.exec", return_value=0):
            self.panel.show_resistance_details("R1", "TX交流电阻")


if __name__ == "__main__":
    unittest.main()
