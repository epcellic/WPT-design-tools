"""V0.8 实测自谐振频率门控策略测试。"""

import unittest

from gui.main_window import MainWindow
from core.parameter_model import validate_and_convert_coil


class SrfPolicyTests(unittest.TestCase):
    def coil(self, measured_srf_mhz=None):
        display = {
            "coil_type": "spiral",
            "material": "铜线",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "wire_diameter": 1.1,
            "spacing": 1.0,
            "temperature_c": 20.0,
            "lead_length": 0.0,
            "winding_direction": 1,
            "R_override": None,
            "measured_srf": measured_srf_mhz,
        }
        converted = validate_and_convert_coil(display)
        self.assertTrue(converted.valid, converted.issues)
        return converted.si_params

    def test_unknown_srf_keeps_q_but_marks_status_unknown(self):
        result = MainWindow.calculate_coil_parameters(
            None, self.coil(), 6.78e6, "TX"
        )
        self.assertEqual(result["srf_status"], "UNKNOWN")
        self.assertIsNotNone(result["Q"])

    def test_below_twenty_percent_of_srf_is_valid(self):
        result = MainWindow.calculate_coil_parameters(
            None, self.coil(40.0), 6.78e6, "TX"
        )
        self.assertEqual(result["srf_status"], "VALID")
        self.assertIsNotNone(result["Q"])

    def test_between_twenty_and_fifty_percent_is_warning(self):
        result = MainWindow.calculate_coil_parameters(
            None, self.coil(20.0), 6.78e6, "TX"
        )
        self.assertEqual(result["srf_status"], "WARNING")
        self.assertIsNotNone(result["Q"])

    def test_at_or_above_half_srf_suppresses_q(self):
        result = MainWindow.calculate_coil_parameters(
            None, self.coil(10.0), 6.78e6, "TX"
        )
        self.assertEqual(result["srf_status"], "REJECT_LINK")
        self.assertIsNone(result["Q"])


if __name__ == "__main__":
    unittest.main()
