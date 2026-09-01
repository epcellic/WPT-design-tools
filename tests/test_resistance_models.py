"""V0.8 交流电阻模型的独立数值和物理不变量测试。"""

import math
import unittest

from scipy.special import iv

from core.calculator import CoilCalculator
from core.material_model import COPPER_RESISTIVITY_20C, MU_0
from core.parameter_model import validate_and_convert_coil


class ResistanceModelTests(unittest.TestCase):
    def planar_wire(self, *, spacing=1.0, frequency_hz=6.78e6):
        turns = 10
        d_in = 50.0
        wire_diameter = 1.1
        d_out = d_in + 2 * turns * wire_diameter + 2 * (turns - 1) * spacing
        display = {
            "coil_type": "spiral",
            "material": "铜线",
            "d_out": d_out,
            "d_in": d_in,
            "n": turns,
            "wire_diameter": wire_diameter,
            "spacing": spacing,
            "temperature_c": 20.0,
            "lead_length": 0.0,
            "winding_direction": 1,
            "R_override": None,
        }
        converted = validate_and_convert_coil(display)
        self.assertTrue(converted.valid, converted.issues)
        return converted.si_params, frequency_hz

    def test_round_skin_factor_matches_independent_modified_bessel_form(self):
        params, frequency_hz = self.planar_wire()
        result = CoilCalculator.calculate_resistance_si(params, frequency_hz)
        radius_m = params["wire_diameter_m"] / 2
        skin_depth_m = math.sqrt(
            COPPER_RESISTIVITY_20C / (math.pi * MU_0 * frequency_hz)
        )
        z = (1 + 1j) * radius_m / skin_depth_m
        independent_factor = (z / 2 * iv(0, z) / iv(1, z)).real
        self.assertAlmostEqual(result.skin_factor, independent_factor, delta=1e-11)

    def test_round_loss_breakdown_is_finite_and_ordered(self):
        params, frequency_hz = self.planar_wire()
        result = CoilCalculator.calculate_resistance_si(params, frequency_hz)
        self.assertEqual(result.model_id, "SOLID_ROUND_BESSEL_TURN_FIELD_SI_V2")
        for value in (
            result.r_dc_ohm,
            result.r_skin_ohm,
            result.r_proximity_ohm,
            result.r_ac_ohm,
        ):
            self.assertTrue(math.isfinite(value))
            self.assertGreaterEqual(value, 0)
        self.assertGreaterEqual(result.r_skin_ohm, result.r_dc_ohm)
        self.assertAlmostEqual(
            result.r_ac_ohm,
            result.r_skin_ohm + result.r_proximity_ohm,
            delta=1e-15,
        )

    def test_tighter_spacing_increases_relative_proximity_loss(self):
        tight, frequency_hz = self.planar_wire(spacing=0.2)
        loose, _ = self.planar_wire(spacing=2.5)
        tight_result = CoilCalculator.calculate_resistance_si(tight, frequency_hz)
        loose_result = CoilCalculator.calculate_resistance_si(loose, frequency_hz)
        self.assertGreater(
            tight_result.r_proximity_ohm / tight_result.r_skin_ohm,
            loose_result.r_proximity_ohm / loose_result.r_skin_ohm,
        )

    def test_round_ac_resistance_increases_with_frequency(self):
        params, _ = self.planar_wire()
        low = CoilCalculator.calculate_resistance_si(params, 100e3)
        high = CoilCalculator.calculate_resistance_si(params, 6.78e6)
        self.assertGreater(high.r_ac_ohm, low.r_ac_ohm)

    def test_pcb_reports_rectangular_skin_and_approximate_proximity(self):
        display = {
            "coil_type": "spiral",
            "material": "PCB",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "width": 1.1,
            "spacing": 1.0,
            "thickness": 0.035,
            "temperature_c": 20.0,
            "lead_length": 0.0,
            "winding_direction": 1,
            "R_override": None,
        }
        converted = validate_and_convert_coil(display)
        self.assertTrue(converted.valid, converted.issues)
        result = CoilCalculator.calculate_resistance_si(converted.si_params, 6.78e6)
        self.assertEqual(
            result.model_id,
            "PCB_RECTANGULAR_SKIN_EQUIV_ROUND_PROXIMITY_SI_V2",
        )
        self.assertGreater(result.r_proximity_ohm, 0)
        self.assertAlmostEqual(
            result.r_ac_ohm,
            result.r_skin_ohm + result.r_proximity_ohm,
            delta=1e-15,
        )

    def test_tube_and_litz_are_explicit_lower_bounds(self):
        common = {
            "coil_type": "spiral",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "spacing": 1.0,
            "temperature_c": 20.0,
            "lead_length": 0.0,
            "winding_direction": 1,
            "R_override": None,
        }
        displays = [
            {
                **common,
                "material": "铜管",
                "tube_outer_diameter": 1.1,
                "tube_wall_thickness": 0.3,
            },
            {
                **common,
                "material": "利兹线",
                "bundle_diameter": 1.1,
                "n_strands": 100,
                "d_strand": 0.08,
                "twist_pitch": 25.0,
                "length_factor": 1.08,
            },
        ]
        for display in displays:
            with self.subTest(material=display["material"]):
                converted = validate_and_convert_coil(display)
                self.assertTrue(converted.valid, converted.issues)
                result = CoilCalculator.calculate_resistance_si(
                    converted.si_params, 6.78e6
                )
                self.assertIn("LOWER_BOUND", result.model_id)
                self.assertEqual(result.r_proximity_ohm, 0.0)
                self.assertAlmostEqual(result.r_ac_ohm, result.r_skin_ohm)
                self.assertIn("下界", result.warning)


if __name__ == "__main__":
    unittest.main()
