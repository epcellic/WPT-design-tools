"""V0.8 逐匝互感、耦合和理想 SS 链路回归测试。"""

import math
import unittest

from core.calculator import CoilCalculator
from core.parameter_model import validate_and_convert_coil


class LinkModelTests(unittest.TestCase):
    def setUp(self):
        common = {
            "coil_type": "spiral",
            "temperature_c": 20.0,
            "winding_direction": 1,
            "R_override": None,
        }
        self.pcb_display = {
            **common,
            "material": "PCB",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "width": 1.1,
            "spacing": 1.0,
            "thickness": 0.035,
            "lead_length": 0.0,
        }
        self.wire_display = {
            **common,
            "material": "铜线",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "wire_diameter": 1.1,
            "spacing": 1.0,
            "lead_length": 0.0,
        }
        self.tube_display = {
            **common,
            "material": "铜管",
            "d_out": 116.0,
            "d_in": 60.0,
            "n": 6,
            "tube_outer_diameter": 3.0,
            "tube_wall_thickness": 0.5,
            "spacing": 2.0,
            "lead_length": 150.0,
        }

    def normalize(self, display):
        result = validate_and_convert_coil(display)
        self.assertTrue(result.valid, result.issues)
        return result.si_params

    def test_single_loop_matches_grover_elliptic_integral_reference(self):
        # a=b=z=50 mm，按 Grover/Maxwell 完全椭圆积分式预先复算。
        mutual_h = CoilCalculator.calculate_coaxial_loop_mutual_inductance_si(
            0.05, 0.05, 0.05
        )
        self.assertAlmostEqual(mutual_h, 2.4703923150729645e-8, delta=3e-20)

    def test_single_loop_far_field_matches_magnetic_dipole_limit(self):
        radius_1_m = 0.01
        radius_2_m = 0.02
        separation_m = 10.0
        actual_h = CoilCalculator.calculate_coaxial_loop_mutual_inductance_si(
            radius_1_m, radius_2_m, separation_m
        )
        expected_h = (
            CoilCalculator.MU_0 * math.pi * radius_1_m**2 * radius_2_m**2
            / (2 * separation_m**3)
        )
        self.assertAlmostEqual(actual_h / expected_h, 1.0, delta=2e-5)

    def test_turn_sum_is_reciprocal_and_decreases_with_distance(self):
        tx = self.normalize(self.wire_display)
        rx = self.normalize(self.tube_display)
        mutual_tx_rx, _ = CoilCalculator.calculate_mutual_inductance_si(tx, rx, 0.05)
        mutual_rx_tx, _ = CoilCalculator.calculate_mutual_inductance_si(rx, tx, 0.05)
        farther_mutual, _ = CoilCalculator.calculate_mutual_inductance_si(tx, rx, 0.10)
        self.assertAlmostEqual(mutual_tx_rx, mutual_rx_tx, delta=1e-18)
        self.assertGreater(abs(mutual_tx_rx), abs(farther_mutual))

    def test_winding_direction_changes_m_and_k_sign_not_efficiency(self):
        tx = self.normalize(self.pcb_display)
        rx_positive = self.normalize(self.pcb_display)
        rx_negative = self.normalize({**self.pcb_display, "winding_direction": -1})
        inductance_h, _ = CoilCalculator.calculate_inductance_si(tx)
        resistance_ohm = CoilCalculator.calculate_resistance_si(tx, 6.78e6).r_ac_ohm

        positive_m, _ = CoilCalculator.calculate_mutual_inductance_si(
            tx, rx_positive, 0.05
        )
        negative_m, _ = CoilCalculator.calculate_mutual_inductance_si(
            tx, rx_negative, 0.05
        )
        positive_k = CoilCalculator.calculate_coupling_coefficient_si(
            positive_m, inductance_h, inductance_h
        )
        negative_k = CoilCalculator.calculate_coupling_coefficient_si(
            negative_m, inductance_h, inductance_h
        )
        positive_eta, positive_load, _ = CoilCalculator.calculate_ss_link_performance_si(
            6.78e6, positive_m, resistance_ohm, resistance_ohm
        )
        negative_eta, negative_load, _ = CoilCalculator.calculate_ss_link_performance_si(
            6.78e6, negative_m, resistance_ohm, resistance_ohm
        )

        self.assertAlmostEqual(negative_m, -positive_m, delta=1e-18)
        self.assertAlmostEqual(negative_k, -positive_k, delta=1e-15)
        self.assertAlmostEqual(negative_eta, positive_eta, delta=1e-15)
        self.assertAlmostEqual(negative_load, positive_load, delta=1e-12)

    def test_screenshot_wire_tube_case_uses_corrected_link_model(self):
        tx = self.normalize(self.wire_display)
        rx = self.normalize(self.tube_display)
        frequency_hz = 6.78e6
        inductance_1_h, _ = CoilCalculator.calculate_inductance_si(tx)
        inductance_2_h, _ = CoilCalculator.calculate_inductance_si(rx)
        resistance_1_ohm = CoilCalculator.calculate_resistance_si(
            tx, frequency_hz
        ).r_ac_ohm
        resistance_2_ohm = CoilCalculator.calculate_resistance_si(
            rx, frequency_hz
        ).r_ac_ohm
        mutual_h, model_id = CoilCalculator.calculate_mutual_inductance_si(
            tx, rx, 0.05
        )
        coupling = CoilCalculator.calculate_coupling_coefficient_si(
            mutual_h, inductance_1_h, inductance_2_h
        )
        efficiency, optimal_load_ohm, link_quality = (
            CoilCalculator.calculate_ss_link_performance_si(
                frequency_hz, mutual_h, resistance_1_ohm, resistance_2_ohm
            )
        )

        self.assertEqual(model_id, "COAXIAL_CIRCULAR_TURN_SUM_SI_V1")
        self.assertAlmostEqual(mutual_h * 1e6, 0.7540707726, places=8)
        # V0.7 自感改用 Mohan 电流片模型后，M 不变，k 按新自感重算。
        self.assertAlmostEqual(coupling, 0.1203978616, places=9)
        # V0.8 更新交流电阻后，不再把 V0.7 的经验电阻所导出的效率锁成基准。
        # 这里直接从 R1/R2/M 独立复算理想 SS 链路表达式。
        omega = 2 * math.pi * frequency_hz
        expected_link_quality = omega**2 * mutual_h**2 / (
            resistance_1_ohm * resistance_2_ohm
        )
        expected_efficiency = expected_link_quality / (
            1 + math.sqrt(1 + expected_link_quality)
        ) ** 2
        expected_load = resistance_2_ohm * math.sqrt(1 + expected_link_quality)
        self.assertAlmostEqual(link_quality, expected_link_quality, delta=1e-10)
        self.assertAlmostEqual(efficiency, expected_efficiency, delta=1e-15)
        self.assertAlmostEqual(optimal_load_ohm, expected_load, delta=1e-12)
        self.assertAlmostEqual(efficiency * 100, 98.21457200, places=6)
        self.assertAlmostEqual(optimal_load_ohm, 14.59717907, places=6)
        self.assertGreater(link_quality, 0)
        self.assertLess(abs(coupling), 1)
        self.assertNotAlmostEqual(optimal_load_ohm, 94.382131, places=2)

    def test_overlapping_filaments_are_rejected_without_clamping(self):
        with self.assertRaisesRegex(ValueError, "有限截面"):
            CoilCalculator.calculate_coaxial_loop_mutual_inductance_si(0.05, 0.05, 0.0)

    def test_coupling_larger_than_one_is_an_error(self):
        with self.assertRaisesRegex(ValueError, r"\|k\| > 1"):
            CoilCalculator.calculate_coupling_coefficient_si(2.0, 1.0, 1.0)

    def test_legacy_efficiency_entry_uses_same_ss_expression(self):
        q1 = 845.60
        q2 = 1212.58
        coupling = 0.1214804269
        actual, critical = CoilCalculator.calculate_maximum_efficiency(q1, q2, coupling)
        link_quality = coupling**2 * q1 * q2
        expected = link_quality / (1 + math.sqrt(1 + link_quality)) ** 2
        self.assertAlmostEqual(actual, expected, delta=1e-15)
        self.assertAlmostEqual(critical, 1 / math.sqrt(q1 * q2), delta=1e-15)


if __name__ == "__main__":
    unittest.main()
