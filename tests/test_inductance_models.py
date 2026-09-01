"""V0.7 可追溯自感模型的文献基准与物理不变量测试。"""

import unittest

from core.calculator import CoilCalculator


class InductanceModelTests(unittest.TestCase):
    def test_mohan_circular_reference_case(self):
        # Mohan 1999 圆形电流片式：Dout=90 mm, Din=50 mm, N=10。
        actual_h = CoilCalculator.calculate_mohan_planar_inductance_si(
            0.090, 0.050, 10
        )
        self.assertAlmostEqual(actual_h, 9.540863542385045e-6, delta=2e-18)

    def test_mohan_model_scales_with_size_and_turns_squared(self):
        base_h = CoilCalculator.calculate_mohan_planar_inductance_si(
            0.090, 0.050, 10
        )
        scaled_h = CoilCalculator.calculate_mohan_planar_inductance_si(
            0.180, 0.100, 20
        )
        self.assertAlmostEqual(scaled_h / base_h, 8.0, delta=1e-12)

    def test_nagaoka_square_solenoid_reference_coefficient(self):
        # Nagaoka表/椭圆积分基准：电流片长度等于直径时 K_N≈0.6884226073。
        coefficient = CoilCalculator.calculate_nagaoka_coefficient_si(0.050, 0.050)
        self.assertAlmostEqual(coefficient, 0.6884226073203766, delta=2e-14)

    def test_nagaoka_long_solenoid_limit(self):
        coefficient = CoilCalculator.calculate_nagaoka_coefficient_si(0.001, 1.0)
        self.assertGreater(coefficient, 0.9995)
        self.assertLessEqual(coefficient, 1.0)

    def test_nagaoka_reference_inductance_and_model_ids(self):
        solenoid_h = CoilCalculator.calculate_nagaoka_solenoid_inductance_si(
            0.050, 0.040, 20
        )
        self.assertAlmostEqual(solenoid_h, 15.7443290647109e-6, delta=3e-17)

        planar_params = {
            "geometry_type": "planar_circular",
            "turns": 10,
            "outer_diameter_m": 0.090,
            "inner_diameter_m": 0.050,
            "conductor_width_m": 0.0011,
            "spacing_m": 0.001,
        }
        solenoid_params = {
            "geometry_type": "solenoid_single_layer",
            "turns": 20,
            "center_diameter_m": 0.050,
            "current_sheet_length_m": 0.040,
        }
        _, planar_model = CoilCalculator.calculate_inductance_si(planar_params)
        _, solenoid_model = CoilCalculator.calculate_inductance_si(solenoid_params)
        self.assertEqual(
            planar_model, "PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1"
        )
        self.assertEqual(
            solenoid_model, "SOLENOID_NAGAOKA_CURRENT_SHEET_SI_V1"
        )

    def test_current_sheet_models_reject_single_turn(self):
        with self.assertRaisesRegex(ValueError, "至少需要 2 匝"):
            CoilCalculator.calculate_mohan_planar_inductance_si(0.09, 0.05, 1)
        with self.assertRaisesRegex(ValueError, "至少需要 2 匝"):
            CoilCalculator.calculate_nagaoka_solenoid_inductance_si(0.05, 0.04, 1)


if __name__ == "__main__":
    unittest.main()
