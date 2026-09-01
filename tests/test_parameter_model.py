"""参数冲突、SI 换算和五类导体组合的回归测试。"""

import math
import unittest

from core.calculator import CoilCalculator
from core.parameter_model import (
    validate_and_convert_coil,
    validate_and_convert_system,
    validate_measured_resistance_applicability,
)


class ParameterModelTests(unittest.TestCase):
    def setUp(self):
        self.planar = {
            "coil_type": "spiral",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "spacing": 1.0,
            "temperature_c": 20.0,
            "lead_length": 100.0,
            "winding_direction": 1,
            "R_override": None,
        }
        self.solenoid = {
            "coil_type": "solenoid",
            "diameter": 50.0,
            "length": 39.0,
            "n": 20,
            "pitch": 2.0,
            "temperature_c": 20.0,
            "lead_length": 100.0,
            "winding_direction": 1,
            "R_override": None,
        }

    def supported_combinations(self):
        return [
            dict(self.planar, material="PCB", width=1.1, thickness=0.035),
            dict(self.planar, material="铜线", wire_diameter=1.1),
            dict(
                self.planar,
                material="铜管",
                tube_outer_diameter=1.1,
                tube_wall_thickness=0.3,
            ),
            dict(
                self.planar,
                material="利兹线",
                bundle_diameter=1.1,
                n_strands=100,
                d_strand=0.08,
                twist_pitch=25.0,
                length_factor=1.08,
            ),
            dict(self.solenoid, material="铜线", wire_diameter=1.0),
            dict(
                self.solenoid,
                material="铜管",
                tube_outer_diameter=1.0,
                tube_wall_thickness=0.2,
            ),
            dict(
                self.solenoid,
                material="利兹线",
                bundle_diameter=1.0,
                n_strands=100,
                d_strand=0.08,
                twist_pitch=25.0,
                length_factor=1.08,
            ),
        ]

    def test_all_supported_combinations_convert_and_calculate(self):
        for display in self.supported_combinations():
            with self.subTest(coil_type=display["coil_type"], material=display["material"]):
                result = validate_and_convert_coil(display)
                self.assertTrue(result.valid, result.issues)
                inductance_h, _ = CoilCalculator.calculate_inductance_si(result.si_params)
                resistance = CoilCalculator.calculate_resistance_si(result.si_params, 6.78e6)
                quality = CoilCalculator.calculate_quality_factor_si(
                    inductance_h, resistance.r_ac_ohm, 6.78e6
                )
                for value in (
                    inductance_h,
                    resistance.r_dc_ohm,
                    resistance.r_ac_ohm,
                    quality,
                ):
                    self.assertTrue(math.isfinite(value))
                    self.assertGreater(value, 0)

    def test_display_units_convert_to_si(self):
        result = validate_and_convert_coil(self.supported_combinations()[0])
        self.assertAlmostEqual(result.si_params["temperature_k"], 293.15)
        self.assertAlmostEqual(result.si_params["lead_length_m"], 0.1)
        system = validate_and_convert_system(6.78, 50.0)
        self.assertTrue(system.valid)
        self.assertAlmostEqual(system.si_params["frequency_hz"], 6.78e6)
        self.assertAlmostEqual(system.si_params["axial_separation_m"], 0.05)

    def test_planar_redundant_dimensions_conflict(self):
        display = dict(self.supported_combinations()[0], d_out=100.0)
        result = validate_and_convert_coil(display)
        self.assertFalse(result.valid)
        self.assertIn("planar_envelope_conflict", [issue.code for issue in result.issues])

    def test_solenoid_pitch_and_envelope_conflicts(self):
        overlap = dict(self.supported_combinations()[4], pitch=0.5)
        result = validate_and_convert_coil(overlap)
        codes = [issue.code for issue in result.issues]
        self.assertIn("solenoid_turn_overlap", codes)
        self.assertIn("solenoid_envelope_conflict", codes)

    def test_tube_wall_must_leave_hollow_inner_diameter(self):
        display = dict(self.supported_combinations()[2], tube_wall_thickness=0.6)
        result = validate_and_convert_coil(display)
        self.assertIn("tube_wall_conflict", [issue.code for issue in result.issues])

    def test_litz_bundle_must_contain_all_strands(self):
        display = dict(self.supported_combinations()[3], bundle_diameter=0.2)
        result = validate_and_convert_coil(display)
        codes = [issue.code for issue in result.issues]
        self.assertTrue({"bundle_smaller_than_strand", "litz_packing_conflict"} & set(codes))

    def test_winding_direction_is_required(self):
        display = dict(self.supported_combinations()[0])
        display["winding_direction"] = None
        result = validate_and_convert_coil(display)
        self.assertIn("invalid_winding_direction", [issue.code for issue in result.issues])

    def test_temperature_must_stay_in_material_model_range(self):
        display = dict(self.supported_combinations()[0], temperature_c=300.0)
        result = validate_and_convert_coil(display)
        self.assertIn("invalid_temperature", [issue.code for issue in result.issues])

    def test_single_turn_requires_a_finite_section_model(self):
        display = dict(
            self.supported_combinations()[0],
            n=1,
            d_out=52.2,
        )
        result = validate_and_convert_coil(display)
        self.assertIn(
            "unsupported_single_turn_inductance",
            [issue.code for issue in result.issues],
        )

    def test_mohan_spacing_domain_is_enforced(self):
        display = dict(
            self.supported_combinations()[0],
            spacing=3.31,
            d_out=131.58,
        )
        result = validate_and_convert_coil(display)
        self.assertIn(
            "planar_current_sheet_spacing_ratio",
            [issue.code for issue in result.issues],
        )

    def test_measured_resistance_requires_measurement_conditions(self):
        display = dict(self.supported_combinations()[1], R_override=0.75)
        result = validate_and_convert_coil(display)
        codes = {issue.code for issue in result.issues}
        self.assertIn("missing_measured_resistance_frequency", codes)
        self.assertIn("missing_measured_resistance_temperature", codes)

    def test_measurement_metadata_and_srf_convert_to_si(self):
        display = dict(
            self.supported_combinations()[1],
            R_override=0.75,
            R_override_frequency=6.78,
            R_override_temperature_c=25.0,
            measured_srf=30.0,
            temperature_c=25.0,
        )
        result = validate_and_convert_coil(display)
        self.assertTrue(result.valid, result.issues)
        self.assertAlmostEqual(result.si_params["measured_resistance_ohm"], 0.75)
        self.assertAlmostEqual(
            result.si_params["measured_resistance_frequency_hz"], 6.78e6
        )
        self.assertAlmostEqual(
            result.si_params["measured_resistance_temperature_k"], 298.15
        )
        self.assertAlmostEqual(result.si_params["measured_srf_hz"], 30e6)

    def test_measured_resistance_point_mismatch_is_rejected(self):
        display = dict(
            self.supported_combinations()[1],
            R_override=0.75,
            R_override_frequency=6.0,
            R_override_temperature_c=30.1,
        )
        result = validate_and_convert_coil(display)
        self.assertTrue(result.valid, result.issues)
        issues = validate_measured_resistance_applicability(
            result.si_params, 6.78e6
        )
        codes = {issue.code for issue in issues}
        self.assertIn("measured_resistance_frequency_mismatch", codes)
        self.assertIn("measured_resistance_temperature_mismatch", codes)

    def test_measurement_metadata_without_resistance_is_conflict(self):
        display = dict(
            self.supported_combinations()[1],
            R_override_frequency=6.78,
            R_override_temperature_c=20.0,
        )
        result = validate_and_convert_coil(display)
        self.assertIn(
            "measurement_metadata_without_resistance",
            [issue.code for issue in result.issues],
        )

    def test_invalid_optional_measurement_text_is_not_treated_as_blank(self):
        resistance = validate_and_convert_coil(
            dict(self.supported_combinations()[1], R_override="not-a-number")
        )
        srf = validate_and_convert_coil(
            dict(self.supported_combinations()[1], measured_srf="not-a-number")
        )
        self.assertIn(
            "invalid_measured_resistance",
            [issue.code for issue in resistance.issues],
        )
        self.assertIn("invalid_measured_srf", [issue.code for issue in srf.issues])


if __name__ == "__main__":
    unittest.main()
