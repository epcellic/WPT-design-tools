"""平面线圈四项主动约束、只读推算值和小数匝回归测试。"""

import math
import os
import unittest

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtGui import QValidator
from PyQt6.QtWidgets import QApplication, QLabel

from core.calculator import CoilCalculator
from core.parameter_model import derive_planar_geometry, validate_and_convert_coil
from core.visualizer import CoilVisualizer
from gui.coil_panel import CoilPanel


def active_pcb(**overrides):
    params = {
        "coil_type": "spiral",
        "material": "PCB",
        "outer_radius": 45.0,
        "n": 10.0,
        "width": 1.1,
        "spacing": 1.0,
        "thickness": 0.035,
        "temperature_c": 20.0,
        "lead_length": 0.0,
        "winding_direction": 1,
        "R_override": None,
    }
    params.update(overrides)
    return params


class SimplifiedPlanarGeometryTests(unittest.TestCase):
    @staticmethod
    def display_with_derived(n=10.0):
        display = active_pcb(n=n)
        converted = validate_and_convert_coil(display)
        assert converted.valid, converted.issues
        geometry = converted.si_params["derived_geometry"]
        display.update(
            d_out=geometry["outer_diameter_mm"],
            d_in=geometry["inner_diameter_mm"],
            derived_geometry=geometry,
        )
        return display

    def test_four_active_constraints_use_actual_rotation_count(self):
        geometry = derive_planar_geometry(45.0, 10.0, 1.1, 1.0)
        self.assertAlmostEqual(geometry["outer_center_radius_mm"], 45.0)
        self.assertAlmostEqual(geometry["outer_edge_radius_mm"], 45.55)
        self.assertAlmostEqual(geometry["outer_diameter_mm"], 91.1)
        self.assertAlmostEqual(geometry["inner_radius_mm"], 23.45)
        self.assertAlmostEqual(geometry["inner_diameter_mm"], 46.9)
        self.assertAlmostEqual(geometry["center_pitch_mm"], 2.1)
        self.assertAlmostEqual(
            geometry["outer_center_radius_mm"]
            - geometry["inner_center_radius_mm"],
            10.0 * 2.1,
        )

        converted = validate_and_convert_coil(active_pcb())
        self.assertTrue(converted.valid, converted.issues)
        self.assertAlmostEqual(converted.si_params["outer_diameter_m"], 0.0911)
        self.assertAlmostEqual(converted.si_params["inner_diameter_m"], 0.0469)

    def test_two_turn_input_draws_two_actual_rotations(self):
        display = self.display_with_derived(2.0)
        geometry = display["derived_geometry"]
        radii, weights = CoilVisualizer.planar_turn_geometry(display)
        points = CoilVisualizer.create_planar_centerline_points(
            radii,
            weights,
            inner_center_radius_mm=geometry["inner_center_radius_mm"],
            outer_center_radius_mm=geometry["outer_center_radius_mm"],
        )
        angles = np.unwrap(np.arctan2(points[:, 1], points[:, 0]))
        self.assertAlmostEqual(
            float((angles[-1] - angles[0]) / (2 * np.pi)), 2.0, places=6
        )
        self.assertAlmostEqual(geometry["inner_diameter_mm"], 80.5)
        converted = validate_and_convert_coil(active_pcb(n=2.0))
        inductance_h, model_id = CoilCalculator.calculate_inductance_si(
            converted.si_params
        )
        self.assertAlmostEqual(inductance_h, 0.7946804567915306e-6, delta=1e-18)
        self.assertEqual(model_id, "PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1")

    def test_radius_too_small_marks_all_four_active_constraints(self):
        result = validate_and_convert_coil(active_pcb(outer_radius=10.0))
        issue = next(
            item
            for item in result.issues
            if item.code == "planar_inner_clearance_nonpositive"
        )
        self.assertEqual(
            set(issue.fields), {"outer_radius", "n", "width", "spacing"}
        )

    def test_fractional_turns_are_not_truncated(self):
        converted = validate_and_convert_coil(active_pcb(n=5.5))
        self.assertTrue(converted.valid, converted.issues)
        params = converted.si_params
        self.assertEqual(params["turns"], 5.5)
        self.assertEqual(len(params["turn_weights"]), 6)
        self.assertAlmostEqual(sum(params["turn_weights"]), 5.5)
        self.assertAlmostEqual(params["turn_weights"][-1], 0.5)
        self.assertTrue(params["fractional_turns"])

        inductance_h, model_id = CoilCalculator.calculate_inductance_si(params)
        resistance = CoilCalculator.calculate_resistance_si(params, 6.78e6)
        mutual_h, mutual_model = CoilCalculator.calculate_mutual_inductance_si(
            params, params, 0.05
        )
        for value in (inductance_h, resistance.r_ac_ohm, mutual_h):
            self.assertTrue(math.isfinite(value))
            self.assertGreater(value, 0)
        self.assertIn("FRACTIONAL", model_id)
        self.assertIn("FRACTIONAL", mutual_model)

    def test_fractional_solenoid_turns_remain_unsupported(self):
        result = validate_and_convert_coil(
            {
                "coil_type": "solenoid",
                "material": "铜线",
                "diameter": 50.0,
                "length": 39.0,
                "n": 5.5,
                "pitch": 2.0,
                "wire_diameter": 1.0,
                "temperature_c": 20.0,
                "lead_length": 0.0,
                "winding_direction": 1,
                "R_override": None,
            }
        )
        self.assertIn(
            "fractional_solenoid_turns_unsupported",
            {issue.code for issue in result.issues},
        )

    def test_3d_geometry_exactly_matches_the_four_active_constraints(self):
        display = self.display_with_derived()
        geometry = CoilVisualizer.planar_annotation_geometry(display)
        radii, weights = CoilVisualizer.planar_turn_geometry(display)
        self.assertAlmostEqual(geometry["outer_radius_mm"], 45.0)
        self.assertAlmostEqual(geometry["outer_center_radius_mm"], 45.0)
        self.assertAlmostEqual(geometry["outer_edge_radius_mm"], 45.55)
        self.assertAlmostEqual(geometry["conductor_width_mm"], 1.1)
        self.assertAlmostEqual(geometry["spacing_mm"], 1.0)
        np.testing.assert_allclose(np.diff(radii), 2.1, atol=1e-12)
        np.testing.assert_allclose(weights, np.ones(10), atol=0)

        mesh = CoilVisualizer.create_mesh_from_params(display)
        mesh_radius = np.hypot(mesh.points[:, 0], mesh.points[:, 1])
        # 主动半径止于 45 mm 中心线；实体外缘还要加半个 1.1 mm 线宽。
        # 管道截面由 VTK 多边形离散，外缘极值误差小于 0.0003 mm。
        self.assertAlmostEqual(float(mesh_radius.max()), 45.55, delta=3e-4)
        self.assertAlmostEqual(mesh.bounds[5] - mesh.bounds[4], 0.035, places=9)

        # 预览中心线应有明确的径向渐变，而不是所有采样点都落在同心圆上。
        centerline = CoilVisualizer.create_planar_centerline_points(radii, weights)
        path_radius = np.hypot(centerline[:, 0], centerline[:, 1])
        self.assertGreater(float(np.ptp(path_radius)), 15.0)

    def test_fractional_3d_path_is_continuous_archimedean_spiral(self):
        display = self.display_with_derived(5.5)
        derived = display["derived_geometry"]
        radii, weights = CoilVisualizer.planar_turn_geometry(display)
        points = CoilVisualizer.create_planar_centerline_points(
            radii,
            weights,
            inner_center_radius_mm=derived["inner_center_radius_mm"],
            outer_center_radius_mm=derived["outer_center_radius_mm"],
        )
        self.assertAlmostEqual(weights[-1], 0.5)
        path_radius = np.hypot(points[:, 0], points[:, 1])
        self.assertAlmostEqual(
            path_radius[-1], derived["outer_center_radius_mm"], places=9
        )
        self.assertGreater(float(np.ptp(path_radius)), 8.0)
        self.assertGreaterEqual(float(np.min(np.diff(path_radius))), -1e-10)
        angles = np.unwrap(np.arctan2(points[:, 1], points[:, 0]))
        # n=5.5 就是连续中心线实际旋转 5.5 圈，不再减去一圈。
        self.assertAlmostEqual(
            float((angles[-1] - angles[0]) / (2 * np.pi)), 5.5, places=6
        )
        self.assertAlmostEqual(
            float((path_radius[-1] - path_radius[0])
                  / (angles[-1] - angles[0])),
            2.1 / (2 * np.pi),
            places=6,
        )
        # 连续路径首尾只采样一次，不重复采样同一点造成视觉闭合。
        self.assertEqual(len(np.unique(points, axis=0)), len(points))
        poly = CoilVisualizer._planar_centerline_polydata(radii, weights)
        self.assertEqual(poly.n_lines, 1)

    def test_integer_3d_path_remains_open_without_duplicate_endpoint(self):
        display = self.display_with_derived(10.0)
        derived = display["derived_geometry"]
        radii, weights = CoilVisualizer.planar_turn_geometry(display)
        points = CoilVisualizer.create_planar_centerline_points(
            radii,
            weights,
            inner_center_radius_mm=derived["inner_center_radius_mm"],
            outer_center_radius_mm=derived["outer_center_radius_mm"],
        )
        self.assertEqual(len(np.unique(points, axis=0)), len(points))
        self.assertGreater(float(np.linalg.norm(points[-1] - points[0])), 1e-3)
        radial = np.hypot(points[:, 0], points[:, 1])
        self.assertGreater(float(np.ptp(radial)), 15.0)
        self.assertGreaterEqual(float(np.min(np.diff(radial))), -1e-10)
        angles = np.unwrap(np.arctan2(points[:, 1], points[:, 0]))
        # 10 匝就是 10 个完整旋转；因此起止点同向但半径不同。
        self.assertAlmostEqual(
            float((angles[-1] - angles[0]) / (2 * np.pi)), 10.0, places=6
        )
        self.assertAlmostEqual(
            float(np.mod(angles[-1] - angles[0], 2 * np.pi)),
            0.0,
            places=6,
        )

        poly = CoilVisualizer._planar_centerline_polydata(radii, weights)
        # 整数匝同样只有一条开放主螺旋线，不添加任何闭合 cell。
        self.assertEqual(poly.n_lines, 1)
        self.assertEqual(poly.lines[0], len(points))
        self.assertEqual(len(poly.lines), len(points) + 1)

    def test_resistance_length_uses_archimedean_arc_not_ring_sum(self):
        converted = validate_and_convert_coil(active_pcb(n=2.0))
        self.assertTrue(converted.valid, converted.issues)
        params = converted.si_params
        derived = params["derived_geometry"]
        radii = np.asarray(derived["turn_radii_mm"], dtype=float)
        weights = np.asarray(derived["turn_weights"], dtype=float)
        ring_sum_m = float(2 * np.pi * np.sum(radii * weights) / 1000)
        self.assertAlmostEqual(
            params["total_length_m"], params["turn_length_m"], places=15
        )
        self.assertAlmostEqual(
            sum(params["turn_segment_lengths_m"]),
            params["turn_length_m"],
            places=15,
        )
        # 阿基米德螺旋包含径向分量，弧长应略大于中点圆周近似。
        self.assertGreater(params["turn_length_m"], ring_sum_m)

    def test_single_coil_annotations_show_exactly_four_active_values(self):
        class FakePlotter:
            def __init__(self):
                self.labels = []

            def add_mesh(self, *_args, **_kwargs):
                pass

            def add_point_labels(self, _points, labels, **_kwargs):
                self.labels.extend(labels)

        plotter = FakePlotter()
        CoilVisualizer.add_dimension_annotations(
            plotter, "spiral", self.display_with_derived()
        )
        combined = "\n".join(plotter.labels)
        for expected in (
            "R_center = 45.000 mm",
            "N_turns = 10",
            "b_width = 1.100 mm",
            "s_gap = 1.000 mm",
        ):
            self.assertIn(expected, combined)
        self.assertEqual(len(plotter.labels), 4)

    def test_fractional_centerline_radius_annotation_follows_outer_endpoint(self):
        class FakePlotter:
            def __init__(self):
                self.labels = []
                self.points = []

            def add_mesh(self, *_args, **_kwargs):
                pass

            def add_point_labels(self, points, labels, **_kwargs):
                self.points.extend(points)
                self.labels.extend(labels)

        plotter = FakePlotter()
        CoilVisualizer.add_dimension_annotations(
            plotter, "spiral", self.display_with_derived(5.25)
        )
        positions = dict(zip(plotter.labels, plotter.points))
        point = np.asarray(positions["R_center = 45.000 mm"], dtype=float)
        self.assertAlmostEqual(float(np.arctan2(point[1], point[0])), np.pi / 2)


class SimplifiedPlanarUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.panel = CoilPanel("TX", "TX", show_preview=False)

    def tearDown(self):
        self.panel.close()
        self.panel.deleteLater()
        self.app.processEvents()

    def test_only_four_planar_geometry_inputs_are_editable(self):
        keys = set(self.panel.input_widgets)
        self.assertTrue({"outer_radius", "n", "width", "spacing"} <= keys)
        self.assertNotIn("d_out", keys)
        self.assertNotIn("d_in", keys)
        self.assertTrue(self.panel.derived_params_widget.isHidden())
        self.assertTrue(
            all(
                isinstance(item["value_label"], QLabel)
                for item in self.panel.derived_value_labels.values()
            )
        )

    def test_fractional_turn_and_read_only_derived_values_update(self):
        self.panel.input_widgets["n"]["input"].setText("5.5")
        validation = self.panel.validate_inputs(show_dialog=False)
        self.assertTrue(validation.valid, validation.issues)
        self.panel.derived_params_button.setChecked(True)
        self.assertFalse(self.panel.derived_params_widget.isHidden())
        params = self.panel.get_parameters()
        self.assertEqual(params["n"], 5.5)
        self.assertAlmostEqual(params["d_out"], 91.1)
        self.assertAlmostEqual(params["d_in"], 65.8)
        self.assertIn(
            "65.800 mm",
            self.panel.derived_value_labels["inner_diameter_mm"][
                "value_label"
            ].text(),
        )

    def test_planar_turn_validator_accepts_decimal_point(self):
        validator = self.panel.input_widgets["n"]["input"].validator()
        state, value, _ = validator.validate("5.5", 3)
        self.assertEqual(state, QValidator.State.Acceptable)
        self.assertEqual(value, "5.5")

    def test_old_outer_diameter_loads_as_new_outer_radius(self):
        params = self.panel.get_parameters()
        params.pop("outer_radius", None)
        params["d_out"] = 90.0
        params["d_in"] = 50.0
        self.panel.load_parameters(params)
        self.assertEqual(
            self.panel.input_widgets["outer_radius"]["input"].text(), "44.45"
        )


if __name__ == "__main__":
    unittest.main()
