"""V0.11 连续阿基米德 L/M/k 数值模型测试。"""

import math
import statistics
import unittest

from core.calculator import CoilCalculator
from core.inductance_numerical import (
    calculate_planar_spiral_mutual_inductance_si,
    calculate_planar_spiral_self_inductance_si,
)
from core.parameter_model import validate_and_convert_coil


def round_params(
    outer_edge_radius_mm: float,
    turns: float,
    diameter_mm: float,
    spacing_mm: float,
    direction: int = 1,
) -> dict:
    converted = validate_and_convert_coil(
        {
            "coil_type": "spiral",
            "material": "铜线",
            # 公开案例给出实体外缘；当前软件输入改为最外匝中心线半径。
            "outer_radius": outer_edge_radius_mm - diameter_mm / 2.0,
            "n": turns,
            "wire_diameter": diameter_mm,
            "spacing": spacing_mm,
            "temperature_c": 20.0,
            "lead_length": 0.0,
            "winding_direction": direction,
            "R_override": None,
        }
    )
    if not converted.valid:
        raise AssertionError(converted.issues)
    return converted.si_params


class V011NumericalInductanceTests(unittest.TestCase):
    def test_published_archimedean_mutual_case(self):
        params = round_params(102.0, 5.0, 4.0, 6.0)
        result = calculate_planar_spiral_mutual_inductance_si(
            params, params, 0.020
        )
        # Liu 等 2019 表 2：连续螺旋 Neumann-Gauss 结果 2.7974 µH。
        self.assertAlmostEqual(result.value_h * 1e6, 2.7974, delta=5e-5)
        self.assertLessEqual(result.convergence_change, 1e-3)
        self.assertEqual(
            result.model_id, "COAXIAL_ARCHIMEDEAN_NEUMANN_GL4_SI_V1"
        )

    def test_published_self_measurement_acceptance_set(self):
        cases = (
            (49.80, 7, 3.6, 1.40, 2.39),
            (61.80, 10, 3.6, 1.40, 5.43),
            (86.80, 10, 3.6, 3.90, 7.34),
            (87.10, 10, 4.2, 3.30, 7.34),
            (86.80, 15, 3.6, 1.40, 16.63),
            (86.77, 17, 3.6, 0.81, 21.58),
        )
        absolute_errors = []
        for outer_radius, turns, diameter, spacing, measured_uh in cases:
            result = calculate_planar_spiral_self_inductance_si(
                round_params(outer_radius, turns, diameter, spacing)
            )
            absolute_errors.append(
                abs(result.value_h * 1e6 / measured_uh - 1.0) * 100.0
            )
            self.assertLessEqual(result.convergence_change, 2e-3)
        self.assertLess(statistics.median(absolute_errors), 5.0)
        self.assertLess(max(absolute_errors), 10.0)

    def test_formal_calculator_selects_new_models_for_active_round_geometry(self):
        params = round_params(45.0, 10.0, 1.1, 1.0)
        inductance_h, inductance_model = CoilCalculator.calculate_inductance_si(
            params
        )
        mutual_h, mutual_model = CoilCalculator.calculate_mutual_inductance_si(
            params, params, 0.050
        )
        self.assertGreater(inductance_h, 0.0)
        self.assertGreater(mutual_h, 0.0)
        self.assertIn("ARCHIMEDEAN_NEUMANN", inductance_model)
        self.assertEqual(
            mutual_model, "COAXIAL_ARCHIMEDEAN_NEUMANN_GL4_SI_V1"
        )

    def test_reciprocity_direction_and_k_invariant(self):
        tx = round_params(45.0, 6.5, 2.0, 1.0)
        rx = round_params(60.0, 8.25, 2.0, 1.5)
        rx_reverse = round_params(60.0, 8.25, 2.0, 1.5, direction=-1)
        m_tx_rx, _ = CoilCalculator.calculate_mutual_inductance_si(tx, rx, 0.060)
        m_rx_tx, _ = CoilCalculator.calculate_mutual_inductance_si(rx, tx, 0.060)
        m_reverse, _ = CoilCalculator.calculate_mutual_inductance_si(
            tx, rx_reverse, 0.060
        )
        l_tx, _ = CoilCalculator.calculate_inductance_si(tx)
        l_rx, _ = CoilCalculator.calculate_inductance_si(rx)
        coupling = CoilCalculator.calculate_coupling_coefficient_si(
            m_tx_rx, l_tx, l_rx
        )
        self.assertEqual(m_tx_rx, m_rx_tx)
        self.assertEqual(m_reverse, -m_tx_rx)
        self.assertLessEqual(abs(coupling), 1.0)

    def test_touching_conductor_planes_are_rejected(self):
        params = round_params(45.0, 10.0, 1.1, 1.0)
        with self.assertRaisesRegex(ValueError, "接触或重叠"):
            CoilCalculator.calculate_mutual_inductance_si(params, params, 0.001)

    def test_active_round_geometry_is_not_limited_by_mohan_spacing_domain(self):
        params = round_params(80.0, 5.0, 2.0, 7.0)
        inductance_h, model_id = CoilCalculator.calculate_inductance_si(params)
        self.assertGreater(inductance_h, 0.0)
        self.assertIn("ARCHIMEDEAN_NEUMANN", model_id)

    def test_large_radius_two_turn_tube_refines_to_pi_over_256(self):
        converted = validate_and_convert_coil(
            {
                "coil_type": "spiral",
                "material": "铜管",
                # 保持原 120 mm 实体外缘不变，对应中心线半径 119 mm。
                "outer_radius": 119.0,
                "n": 2.0,
                "tube_outer_diameter": 2.0,
                "tube_wall_thickness": 0.5,
                "spacing": 1.0,
                "temperature_c": 20.0,
                "lead_length": 0.0,
                "winding_direction": 1,
                "R_override": None,
            }
        )
        self.assertTrue(converted.valid, converted.issues)
        result = calculate_planar_spiral_self_inductance_si(converted.si_params)
        self.assertAlmostEqual(result.value_h * 1e6, 2.481647218, delta=5e-7)
        self.assertLessEqual(result.convergence_change, 2e-3)
        self.assertAlmostEqual(result.integration_step_rad, math.pi / 256.0)


if __name__ == "__main__":
    unittest.main()
