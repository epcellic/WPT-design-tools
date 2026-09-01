"""V0.9 实测折叠逻辑和共用双线圈几何回归测试。"""

import os
import unittest
from unittest.mock import patch

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QWidget

from core.visualizer import CoilVisualizer
from gui.coil_panel import CoilPanel
from gui.coil_pair_preview import CoilPairPreview


class V09MeasurementUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.frequency_mhz = 6.78
        self.panel = CoilPanel("TX", "TX", show_preview=False)
        self.panel.set_working_frequency_provider(lambda: self.frequency_mhz)

    def tearDown(self):
        self.panel.close()
        self.panel.deleteLater()
        self.app.processEvents()

    def test_only_resistance_is_visible_until_more_is_expanded(self):
        self.assertTrue(self.panel.measurement_more_widget.isHidden())
        self.panel.measurement_more_button.setChecked(True)
        self.assertFalse(self.panel.measurement_more_widget.isHidden())

    def test_resistance_snapshots_frequency_and_conductor_temperature(self):
        self.panel.input_widgets["temperature_c"]["input"].setText("35")
        self.panel.r_override_input["input"].setText("0.75")

        self.assertEqual(
            self.panel.r_override_frequency_input["input"].text(), "6.78"
        )
        self.assertEqual(
            self.panel.r_override_temperature_input["input"].text(), "35"
        )

        # 实测点是快照；工作点后续改变时不应静默改写测量条件。
        self.frequency_mhz = 13.56
        self.panel.input_widgets["temperature_c"]["input"].setText("45")
        self.assertEqual(
            self.panel.r_override_frequency_input["input"].text(), "6.78"
        )
        self.assertEqual(
            self.panel.r_override_temperature_input["input"].text(), "35"
        )

    def test_clearing_resistance_clears_its_conditions_but_not_srf(self):
        self.panel.r_override_input["input"].setText("0.75")
        self.panel.measured_srf_input["input"].setText("30")
        self.panel.r_override_input["input"].clear()

        self.assertEqual(self.panel.r_override_frequency_input["input"].text(), "")
        self.assertEqual(self.panel.r_override_temperature_input["input"].text(), "")
        self.assertEqual(self.panel.measured_srf_input["input"].text(), "30")

    def test_old_project_with_resistance_only_gets_current_snapshot(self):
        params = self.panel.get_parameters()
        params["R_override"] = 0.75
        params["R_override_frequency"] = None
        params["R_override_temperature_c"] = None
        self.panel.load_parameters(params)

        self.assertEqual(
            self.panel.r_override_frequency_input["input"].text(), "6.78"
        )
        self.assertEqual(
            self.panel.r_override_temperature_input["input"].text(), "20"
        )

    def test_sync_button_has_explicit_target_and_emits_request(self):
        requests = []
        self.panel.sync_requested.connect(lambda: requests.append(True))

        self.assertEqual(self.panel.sync_button.text(), "同步RX参数")
        self.assertIn("RX设计参数复制到当前TX", self.panel.sync_button.toolTip())
        self.panel.sync_button.click()

        self.assertEqual(requests, [True])

    def test_design_sync_preserves_target_measurements(self):
        target = CoilPanel("RX", "RX", show_preview=False)
        target.set_working_frequency_provider(lambda: 6.78)
        try:
            source_params = self.panel.get_parameters()
            source_params.update(
                {
                    "outer_radius": 60.0,
                    "n": 6.5,
                    "width": 2.0,
                    "spacing": 1.5,
                    "temperature_c": 35.0,
                    "lead_length": 40.0,
                    "winding_direction": -1,
                    "R_override": 0.25,
                    "R_override_frequency": 6.78,
                    "R_override_temperature_c": 35.0,
                    "measured_srf": 20.0,
                }
            )
            self.panel.load_parameters(source_params)

            target_params = target.get_parameters()
            target_params.update(
                {
                    "R_override": 0.75,
                    "R_override_frequency": 1.0,
                    "R_override_temperature_c": 25.0,
                    "measured_srf": 12.0,
                }
            )
            target.load_parameters(target_params)

            self.panel.copy_design_parameters_to(target)
            synced = target.get_parameters()

            for key in (
                "outer_radius",
                "n",
                "width",
                "spacing",
                "temperature_c",
                "lead_length",
                "winding_direction",
            ):
                self.assertEqual(synced[key], source_params[key])
            self.assertEqual(synced["R_override"], 0.75)
            self.assertEqual(synced["R_override_frequency"], 1.0)
            self.assertEqual(synced["R_override_temperature_c"], 25.0)
            self.assertEqual(synced["measured_srf"], 12.0)
        finally:
            target.close()
            target.deleteLater()


class V09ParameterSyncMainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_each_button_pulls_parameters_from_the_named_other_coil(self):
        class DummyPairPreview(QWidget):
            def __init__(self):
                super().__init__()
                self.last_inputs = None

            def set_inputs(self, tx_params, rx_params, distance):
                self.last_inputs = (tx_params, rx_params, distance)

            def retranslate_ui(self):
                pass

        with patch("gui.main_window.CoilPairPreview", DummyPairPreview), patch(
            "PyQt6.QtCore.QTimer.singleShot"
        ):
            from gui.main_window import MainWindow

            window = MainWindow()
            try:
                window.tx_panel.input_widgets["n"]["input"].setText("2.5")
                window.rx_panel.input_widgets["n"]["input"].setText("7.5")

                # TX 标题的“同步RX参数”：RX -> TX。
                window.tx_panel.sync_button.click()
                self.app.processEvents()
                self.assertEqual(
                    window.tx_panel.input_widgets["n"]["input"].text(), "7.5"
                )

                window.tx_panel.input_widgets["n"]["input"].setText("4.25")
                window.rx_panel.input_widgets["n"]["input"].setText("9")

                # RX 标题的“同步TX参数”：TX -> RX。
                window.rx_panel.sync_button.click()
                self.app.processEvents()
                self.assertEqual(
                    window.rx_panel.input_widgets["n"]["input"].text(), "4.25"
                )
            finally:
                window.close()
                window.deleteLater()


class V09PairGeometryTests(unittest.TestCase):
    def test_dimension_annotations_are_only_added_in_single_coil_modes(self):
        tx_params = {"coil_type": "solenoid"}
        rx_params = {"coil_type": "spiral"}
        plotter = object()
        with patch.object(CoilVisualizer, "add_dimension_annotations") as add:
            CoilPairPreview._add_mode_dimensions(
                plotter, "pair", tx_params, rx_params
            )
            add.assert_not_called()

            CoilPairPreview._add_mode_dimensions(plotter, "tx", tx_params, rx_params)
            add.assert_called_once_with(plotter, "solenoid", tx_params)
            add.reset_mock()

            CoilPairPreview._add_mode_dimensions(plotter, "rx", tx_params, rx_params)
            add.assert_called_once_with(plotter, "spiral", rx_params)

    def test_spiral_annotation_markers_use_separate_regions(self):
        class FakePlotter:
            def __init__(self):
                self.labels = []
                self.points = []

            def add_mesh(self, *_args, **_kwargs):
                pass

            def add_point_labels(self, points, labels, **_kwargs):
                self.points.extend(points)
                self.labels.extend(labels)

        params = {
            "coil_type": "spiral",
            "material": "PCB",
            "outer_radius": 45.0,
            "n": 10.0,
            "width": 1.1,
            "spacing": 1.0,
        }
        plotter = FakePlotter()
        CoilVisualizer.add_dimension_annotations(plotter, "spiral", params)

        positions = dict(zip(plotter.labels, plotter.points))
        self.assertAlmostEqual(
            float(np.arctan2(
                positions["R_center = 45.000 mm"][1],
                positions["R_center = 45.000 mm"][0],
            )),
            0.0,
            places=6,
        )
        self.assertAlmostEqual(
            float(np.arctan2(
                positions["b_width = 1.100 mm"][1],
                positions["b_width = 1.100 mm"][0],
            )),
            np.pi / 2,
            places=6,
        )
        self.assertAlmostEqual(
            float(np.arctan2(
                positions["s_gap = 1.000 mm"][1],
                positions["s_gap = 1.000 mm"][0],
            )),
            -np.pi / 2,
            places=6,
        )

    def test_preview_controls_default_on_without_creating_opengl_window(self):
        # Viewer3D creates a native OpenGL window, which is unavailable in the
        # headless test runner. Replace it only for this control-layout test.
        class DummyViewer(QWidget):
            def __init__(self):
                super().__init__()
                self.plotter = None

        with patch("gui.coil_pair_preview.Viewer3D", DummyViewer):
            preview = CoilPairPreview()
            self.assertTrue(preview.annotations_checkbox.isChecked())
            self.assertTrue(preview.coordinates_checkbox.isChecked())
            self.assertEqual(preview.annotations_checkbox.text(), "显示标注")
            self.assertEqual(preview.coordinates_checkbox.text(), "显示坐标系")
            preview.close()

    def test_preview_checkboxes_gate_annotations_and_coordinate_system(self):
        class DummyViewer(QWidget):
            def __init__(self):
                super().__init__()
                self.plotter = None

        class FakePlotter:
            def __init__(self):
                self.grid_calls = 0
                self.axes_calls = 0

            def remove_bounds_axes(self):
                pass

            def clear(self):
                pass

            def hide_axes(self):
                pass

            def add_mesh(self, *_args, **_kwargs):
                pass

            def show_grid(self, **_kwargs):
                self.grid_calls += 1

            def add_axes(self, **_kwargs):
                self.axes_calls += 1

            def reset_camera(self):
                pass

            def render(self):
                pass

        params = {"coil_type": "spiral", "material": "PCB"}
        fake_plotter = FakePlotter()
        with patch("gui.coil_pair_preview.Viewer3D", DummyViewer):
            preview = CoilPairPreview()
            preview.viewer.plotter = fake_plotter
            with patch.object(
                CoilVisualizer,
                "create_coil_pair_scene",
                return_value=(object(), object()),
            ), patch.object(CoilVisualizer, "add_pair_annotations") as add:
                preview.set_inputs(params, params, 50.0)
                self.assertEqual(add.call_count, 1)
                self.assertEqual(fake_plotter.grid_calls, 1)
                self.assertEqual(fake_plotter.axes_calls, 1)

                preview.annotations_checkbox.setChecked(False)
                self.assertEqual(add.call_count, 1)
                preview.annotations_checkbox.setChecked(True)
                self.assertEqual(add.call_count, 2)

                grid_calls_before_toggle = fake_plotter.grid_calls
                axes_calls_before_toggle = fake_plotter.axes_calls
                preview.coordinates_checkbox.setChecked(False)
                self.assertEqual(fake_plotter.grid_calls, grid_calls_before_toggle)
                self.assertEqual(fake_plotter.axes_calls, axes_calls_before_toggle)
                preview.coordinates_checkbox.setChecked(True)
                self.assertEqual(fake_plotter.grid_calls, grid_calls_before_toggle + 1)
                self.assertEqual(fake_plotter.axes_calls, axes_calls_before_toggle + 1)
            preview.close()

    def test_pair_scene_uses_material_colors_and_requested_reference_distance(self):
        params = {
            "coil_type": "spiral",
            "material": "PCB",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "width": 1.1,
            "thickness": 0.035,
        }
        tx_mesh, rx_mesh = CoilVisualizer.create_coil_pair_scene(params, params, 50.0)

        self.assertAlmostEqual(rx_mesh.center[2] - tx_mesh.center[2], 50.0, places=6)
        self.assertEqual(CoilVisualizer.material_color("PCB"), "#00AA00")
        self.assertEqual(CoilVisualizer.material_color("铜线"), "#B87333")
        self.assertEqual(CoilVisualizer.material_color("铜管"), "#B87333")

    def test_negative_pair_distance_is_rejected(self):
        params = {
            "coil_type": "spiral",
            "material": "铜线",
            "d_out": 90.0,
            "d_in": 50.0,
            "n": 10,
            "wire_diameter": 1.1,
        }
        with self.assertRaises(ValueError):
            CoilVisualizer.create_coil_pair_scene(params, params, -1.0)


if __name__ == "__main__":
    unittest.main()
