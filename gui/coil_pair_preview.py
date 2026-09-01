"""V0.10 共用 TX/RX 空间关系预览。"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.language import tr
from core.visualizer import CoilVisualizer
from gui.viewer_3d import Viewer3D


class CoilPairPreview(QWidget):
    """显示与互感模型一致的同轴、平行、正对线圈场景。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tx_params: dict | None = None
        self._rx_params: dict | None = None
        self._distance_mm = 0.0
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        header = QHBoxLayout()
        self.title_label = QLabel(f"<b>{tr('pair_preview_3d')}</b>")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addStretch()
        header.addWidget(self.title_label)
        header.addStretch()

        self.mode_combo = QComboBox()
        self._populate_modes("pair")
        self.mode_combo.currentIndexChanged.connect(self.refresh_scene)

        # 这两个开关只控制当前运行中的预览，不保存到项目文件或配置文件。
        self.annotations_checkbox = QCheckBox(tr("preview_show_annotations"))
        self.annotations_checkbox.setChecked(True)
        self.annotations_checkbox.toggled.connect(self.refresh_scene)
        self.coordinates_checkbox = QCheckBox(tr("preview_show_coordinates"))
        self.coordinates_checkbox.setChecked(True)
        self.coordinates_checkbox.toggled.connect(self.refresh_scene)
        header.addWidget(self.annotations_checkbox)
        header.addWidget(self.coordinates_checkbox)
        header.addWidget(self.mode_combo)
        layout.addLayout(header)

        self.viewer = Viewer3D()
        self.viewer.setMinimumHeight(260)
        layout.addWidget(self.viewer, stretch=1)

        self.assumption_label = QLabel(tr("pair_preview_assumption"))
        self.assumption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.assumption_label.setProperty("themeRole", "secondaryText")
        layout.addWidget(self.assumption_label)

        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.hide()
        layout.addWidget(self.status_label)

    def _populate_modes(self, selected: str) -> None:
        self.mode_combo.blockSignals(True)
        self.mode_combo.clear()
        self.mode_combo.addItem(tr("preview_pair"), "pair")
        self.mode_combo.addItem(tr("preview_tx_only"), "tx")
        self.mode_combo.addItem(tr("preview_rx_only"), "rx")
        index = self.mode_combo.findData(selected)
        self.mode_combo.setCurrentIndex(index if index >= 0 else 0)
        self.mode_combo.blockSignals(False)

    def set_inputs(self, tx_params: dict, rx_params: dict, distance_mm: float) -> None:
        self._tx_params = dict(tx_params)
        self._rx_params = dict(rx_params)
        self._distance_mm = float(distance_mm)
        self.refresh_scene()

    def clear_scene(self, message: str = "") -> None:
        if self.viewer.plotter is not None:
            try:
                self.viewer.plotter.remove_bounds_axes()
            except Exception:
                pass
            self.viewer.plotter.clear()
            try:
                self.viewer.plotter.hide_axes()
            except Exception:
                pass
            self.viewer.plotter.render()
        self.status_label.setText(message)
        self.status_label.setVisible(bool(message))

    def refresh_scene(self) -> None:
        if self._tx_params is None or self._rx_params is None:
            return
        try:
            mode = self.mode_combo.currentData() or "pair"
            if mode == "pair":
                visible_tx, visible_rx = CoilVisualizer.create_coil_pair_scene(
                    self._tx_params, self._rx_params, self._distance_mm
                )
                if visible_tx is None or visible_rx is None:
                    self.clear_scene(tr("preview_invalid_geometry"))
                    return
            elif mode == "tx":
                # 单线圈视图回到 z=0，便于尺寸线与本体对齐。
                visible_tx = CoilVisualizer.create_mesh_from_params(
                    self._tx_params,
                    CoilVisualizer.material_color(self._tx_params.get("material")),
                    0.0,
                )
                visible_rx = None
            else:
                visible_tx = None
                visible_rx = CoilVisualizer.create_mesh_from_params(
                    self._rx_params,
                    CoilVisualizer.material_color(self._rx_params.get("material")),
                    0.0,
                )
            if visible_tx is None and visible_rx is None:
                self.clear_scene(tr("preview_invalid_geometry"))
                return
            plotter = self.viewer.plotter
            if plotter is None:
                return
            # 清除上一次刷新留下的网格和边界轴。方向轴是 VTK widget，
            # 通过公开 hide_axes/show_axes 接口控制，避免在关闭后仍残留。
            try:
                plotter.remove_bounds_axes()
            except Exception:
                pass
            plotter.clear()
            try:
                plotter.hide_axes()
            except Exception:
                pass
            if visible_tx is not None:
                plotter.add_mesh(
                    visible_tx,
                    color=CoilVisualizer.material_color(
                        self._tx_params.get("material")
                    ),
                    metallic=0.5,
                    roughness=0.5,
                    lighting=True,
                )
            if visible_rx is not None:
                plotter.add_mesh(
                    visible_rx,
                    color=CoilVisualizer.material_color(
                        self._rx_params.get("material")
                    ),
                    metallic=0.5,
                    roughness=0.5,
                    lighting=True,
                )

            if self.coordinates_checkbox.isChecked():
                plotter.show_grid(
                    color="gray",
                    show_xaxis=True,
                    show_yaxis=True,
                    show_zaxis=True,
                    xtitle="X (mm)",
                    ytitle="Y (mm)",
                    ztitle="Z (mm)",
                    grid="front",
                    location="outer",
                )
                plotter.add_axes(
                    line_width=3,
                    color="white",
                    x_color="red",
                    y_color="green",
                    z_color="blue",
                )
            if self.annotations_checkbox.isChecked():
                CoilVisualizer.add_pair_annotations(
                    plotter,
                    visible_tx,
                    visible_rx,
                    self._distance_mm,
                    tr("tx_preview_label"),
                    tr("rx_preview_label"),
                    tr("axial_distance_label").format(distance=self._distance_mm),
                )
                # 双线圈总览保持简洁；仅在单 TX/RX 视图中显示几何参数。
                self._add_mode_dimensions(
                    plotter, mode, self._tx_params, self._rx_params
                )
            plotter.reset_camera()
            # 单个平面线圈默认沿线圈法向俯视，并使用正交投影；这样输入的
            # 圆形外缘不会因 isometric 斜视被投影成椭圆。双线圈总览仍保留
            # 斜视，以便直观看到 TX/RX 的轴向间距。
            active_params = self._tx_params if mode == "tx" else self._rx_params
            if mode in {"tx", "rx"} and active_params.get("coil_type") == "spiral":
                plotter.view_xy()
                plotter.camera.parallel_projection = True
                plotter.reset_camera_clipping_range()
            plotter.render()
            self.status_label.hide()
            self.status_label.clear()
        except Exception as exc:
            self.clear_scene(f"{tr('preview_invalid_geometry')}: {exc}")

    @staticmethod
    def _add_mode_dimensions(
        plotter, mode: str, tx_params: dict, rx_params: dict
    ) -> None:
        """双线圈模式不加单线圈尺寸；单线圈模式只标当前对象。"""
        if mode == "tx":
            CoilVisualizer.add_dimension_annotations(
                plotter, tx_params.get("coil_type"), tx_params
            )
        elif mode == "rx":
            CoilVisualizer.add_dimension_annotations(
                plotter, rx_params.get("coil_type"), rx_params
            )

    def retranslate_ui(self) -> None:
        selected = self.mode_combo.currentData() or "pair"
        self.title_label.setText(f"<b>{tr('pair_preview_3d')}</b>")
        self._populate_modes(selected)
        self.annotations_checkbox.setText(tr("preview_show_annotations"))
        self.coordinates_checkbox.setText(tr("preview_show_coordinates"))
        self.assumption_label.setText(tr("pair_preview_assumption"))
        self.refresh_scene()
