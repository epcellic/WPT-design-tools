"""
线圈参数面板（TX或RX）- 重构版本，包含3D预览
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QComboBox, QPushButton,
                             QGroupBox, QScrollArea, QMessageBox, QSplitter)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QDoubleValidator, QIntValidator
from core.language import tr


class CoilPanelV2(QWidget):
    """线圈参数面板 - 包含3D预览"""

    params_changed = pyqtSignal()

    def __init__(self, title: str, coil_id: str = "TX"):
        super().__init__()
        self.title = title
        self.coil_id = coil_id
        self.input_widgets = {}
        self.viewer = None  # 3D查看器将在init_ui中创建
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # 标题
        title_label = QLabel(f"<h2>{self.title}</h2>")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        # 使用垂直分割器：上半部分3D预览，下半部分参数
        splitter = QSplitter(Qt.Orientation.Vertical)

        # === 上半部分：3D预览 ===
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(0, 0, 0, 0)

        preview_label = QLabel(f"<b>{tr('preview_3d')}</b>")
        preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(preview_label)

        # 导入Viewer3D
        from gui.viewer_3d import Viewer3D
        self.viewer = Viewer3D()
        preview_layout.addWidget(self.viewer)

        splitter.addWidget(preview_widget)

        # === 下半部分：参数输入 ===
        params_widget = QWidget()
        params_layout = QVBoxLayout(params_widget)
        params_layout.setContentsMargins(0, 0, 0, 0)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        # 线圈形式选择
        form_group = QGroupBox(tr("coil_type"))
        form_layout = QVBoxLayout(form_group)

        self.coil_type_combo = QComboBox()
        self.coil_type_combo.addItems([tr("spiral"), tr("solenoid")])
        self.coil_type_combo.currentTextChanged.connect(self.on_coil_type_changed)
        form_layout.addWidget(self.coil_type_combo)

        scroll_layout.addWidget(form_group)

        # 线圈材料选择
        material_group = QGroupBox(tr("coil_material"))
        material_layout = QVBoxLayout(material_group)

        self.material_combo = QComboBox()
        self.material_combo.addItems([
            tr("material_pcb"),
            tr("material_wire"),
            tr("material_tube"),
            tr("material_litz")
        ])
        self.material_combo.currentTextChanged.connect(self.on_material_changed)
        material_layout.addWidget(self.material_combo)

        scroll_layout.addWidget(material_group)

        # 参数输入区域
        self.params_group = QGroupBox(tr("coil_params"))
        self.params_layout = QFormLayout(self.params_group)
        self.params_layout.setSpacing(8)

        scroll_layout.addWidget(self.params_group)

        # 置信内阻（通用）
        override_group = QGroupBox(tr("confidence_resistance"))
        override_layout = QFormLayout(override_group)

        self.r_override_input = self.create_input_with_info(
            "R_override", tr("override_resistance"), tr("unit_ohm")
        )
        override_layout.addRow(self.r_override_input['row_label'],
                              self.r_override_input['row_widget'])

        scroll_layout.addWidget(override_group)

        scroll_layout.addStretch()

        scroll.setWidget(scroll_content)
        params_layout.addWidget(scroll)

        splitter.addWidget(params_widget)

        # 设置分割比例：3D预览40%，参数60%
        splitter.setSizes([400, 600])

        layout.addWidget(splitter)

        # 初始化参数输入
        self.update_parameter_inputs()

        # 显示默认的初始线圈模型
        self.show_default_coil()

    def create_input_with_info(self, param_key: str, label: str,
                               unit: str, validator_type: str = 'double') -> dict:
        """
        创建带信息按钮的输入框

        返回：包含label, input, button的字典
        """
        row_widget = QWidget()
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(5)

        # 输入框
        input_widget = QLineEdit()
        input_widget.setPlaceholderText(f"{tr('placeholder_input')}{label}")

        # 设置验证器
        if validator_type == 'double':
            validator = QDoubleValidator(0.0, 999999.0, 6)
            validator.setNotation(QDoubleValidator.Notation.StandardNotation)
            input_widget.setValidator(validator)
        elif validator_type == 'int':
            validator = QIntValidator(1, 999999)
            input_widget.setValidator(validator)

        input_widget.textChanged.connect(self.on_param_changed)

        # 单位标签
        unit_label = QLabel(unit)
        unit_label.setFixedWidth(50)

        # 信息按钮
        info_btn = QPushButton("ℹ")
        info_btn.setFixedSize(24, 24)
        info_btn.setToolTip(tr("info_title"))
        info_btn.clicked.connect(lambda: self.show_parameter_info(param_key))

        row_layout.addWidget(input_widget, stretch=1)
        row_layout.addWidget(unit_label)
        row_layout.addWidget(info_btn)

        row_label = QLabel(f"{label}:")

        return {
            'key': param_key,
            'row_label': row_label,
            'row_widget': row_widget,
            'input': input_widget,
            'button': info_btn
        }

    def update_parameter_inputs(self):
        """根据线圈类型和材料更新参数输入"""
        # 清除现有输入
        while self.params_layout.count():
            self.params_layout.removeRow(0)

        self.input_widgets.clear()

        coil_type = self.coil_type_combo.currentText()
        material = self.material_combo.currentText()

        # 将显示文本转换为内部标识
        coil_type_key = "spiral" if coil_type == tr("spiral") else "solenoid"
        material_key_map = {
            tr("material_pcb"): "PCB",
            tr("material_wire"): "铜线",
            tr("material_tube"): "铜管",
            tr("material_litz"): "利兹线"
        }
        material_key = material_key_map.get(material, "PCB")

        # 根据组合添加相应的输入框
        if coil_type_key == "spiral":
            # 通用参数
            inputs = [
                ('d_out', tr('outer_diameter'), tr('unit_mm'), 'double', '100'),
                ('d_in', tr('inner_diameter'), tr('unit_mm'), 'double', '50'),
                ('n', tr('turns'), tr('unit_turns'), 'int', '10'),
            ]

            if material_key == "PCB":
                inputs.extend([
                    ('width', tr('trace_width'), tr('unit_mm'), 'double', '2'),
                    ('spacing', tr('trace_spacing'), tr('unit_mm'), 'double', '2'),
                    ('thickness', tr('copper_thickness'), tr('unit_mm'), 'double', '0.035'),
                ])
            elif material_key == "利兹线":
                inputs.extend([
                    ('n_strands', tr('strand_count'), tr('unit_strands'), 'int', '100'),
                    ('d_strand', tr('strand_diameter'), tr('unit_mm'), 'double', '0.1'),
                ])
            else:  # 铜线、铜管
                inputs.append(('wire_diameter', tr('wire_diameter'), tr('unit_mm'), 'double', '1.0'))

        else:  # 螺线管
            inputs = [
                ('diameter', tr('coil_diameter'), tr('unit_mm'), 'double', '50'),
                ('length', tr('coil_length'), tr('unit_mm'), 'double', '100'),
                ('n', tr('turns'), tr('unit_turns'), 'int', '20'),
            ]

            if material_key == "PCB":
                inputs.append(('thickness', tr('copper_thickness'), tr('unit_mm'), 'double', '0.035'))
            elif material_key == "利兹线":
                inputs.extend([
                    ('n_strands', tr('strand_count'), tr('unit_strands'), 'int', '100'),
                    ('d_strand', tr('strand_diameter'), tr('unit_mm'), 'double', '0.1'),
                ])
            else:
                inputs.append(('wire_diameter', tr('wire_diameter'), tr('unit_mm'), 'double', '1.0'))

        # 创建并添加输入框
        for param_key, label, unit, val_type, default_val in inputs:
            widget_dict = self.create_input_with_info(param_key, label, unit, val_type)
            widget_dict['input'].setText(default_val)

            self.params_layout.addRow(widget_dict['row_label'],
                                     widget_dict['row_widget'])
            self.input_widgets[param_key] = widget_dict

    def on_coil_type_changed(self):
        """线圈类型改变"""
        try:
            self.update_parameter_inputs()
            self.params_changed.emit()
        except Exception as e:
            print(f"Error in on_coil_type_changed: {e}")

    def on_material_changed(self):
        """材料改变"""
        try:
            self.update_parameter_inputs()
            self.params_changed.emit()
        except Exception as e:
            print(f"Error in on_material_changed: {e}")

    def on_param_changed(self):
        """参数改变"""
        try:
            self.params_changed.emit()
        except Exception as e:
            print(f"Error in on_param_changed: {e}")

    def show_parameter_info(self, param_key: str):
        """显示参数信息对话框"""
        from core.calculator import CoilCalculator

        info = CoilCalculator.get_parameter_info(param_key)

        msg = QMessageBox(self)
        msg.setWindowTitle(f"{tr('info_title')} - {info['name']}")
        msg.setIcon(QMessageBox.Icon.Information)

        text = f"<h3>{info['name']}</h3>"
        if info['unit']:
            text += f"<p><b>{tr('info_unit')}：</b>{info['unit']}</p>"
        text += f"<p><b>{tr('info_description')}：</b>{info['description']}</p>"
        if info['formula']:
            text += f"<p><b>{tr('info_formula')}：</b></p><pre>{info['formula']}</pre>"

        msg.setText(text)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    def get_parameters(self) -> dict:
        """获取当前所有参数"""
        coil_type_text = self.coil_type_combo.currentText()
        material_text = self.material_combo.currentText()

        # 转换为内部标识
        params = {
            'coil_type': 'spiral' if coil_type_text == tr("spiral") else 'solenoid',
            'material': {
                tr("material_pcb"): "PCB",
                tr("material_wire"): "铜线",
                tr("material_tube"): "铜管",
                tr("material_litz"): "利兹线"
            }.get(material_text, "PCB"),
        }

        # 获取所有输入值
        for key, widget_dict in self.input_widgets.items():
            text = widget_dict['input'].text()
            try:
                if key in ['n', 'n_strands']:
                    params[key] = int(text) if text else 1
                else:
                    params[key] = float(text) if text else 0.0
            except ValueError:
                params[key] = 0.0

        # 置信内阻
        r_override_text = self.r_override_input['input'].text()
        try:
            params['R_override'] = float(r_override_text) if r_override_text else None
        except ValueError:
            params['R_override'] = None

        return params

    def get_material_color(self, material: str) -> str:
        """
        根据材料获取对应的颜色

        参数：
            material: 材料类型（PCB/铜线/铜管/利兹线）

        返回：
            颜色代码
        """
        color_map = {
            "PCB": "#00AA00",      # 绿色（PCB板）
            "铜线": "#B87333",     # 铜色
            "铜管": "#B87333",     # 铜色
            "利兹线": "#FFD700"    # 金色
        }
        return color_map.get(material, "#B87333")  # 默认铜色

    def show_default_coil(self):
        """显示默认的初始线圈模型"""
        try:
            from core.visualizer import CoilVisualizer

            # 获取当前参数
            params = self.get_parameters()

            # 根据材料选择颜色
            color = self.get_material_color(params['material'])

            # 生成默认线圈网格
            if params['coil_type'] == 'spiral':
                d_out = params.get('d_out', 100)
                d_in = params.get('d_in', 50)
                n = params.get('n', 10)

                if params['material'] == "PCB":
                    width = params.get('width', 2)
                    thickness = params.get('thickness', 0.035)
                    mesh = CoilVisualizer.create_pcb_spiral_coil(
                        d_out, d_in, n, width, thickness, color, 0
                    )
                else:
                    wire_diameter = params.get('wire_diameter', 1.0)
                    mesh = CoilVisualizer.create_spiral_coil(
                        d_out, d_in, n, wire_diameter, color, 0
                    )
            else:  # solenoid
                diameter = params.get('diameter', 50)
                length = params.get('length', 100)
                n = params.get('n', 20)
                wire_diameter = params.get('wire_diameter', 1.0)

                mesh = CoilVisualizer.create_solenoid_coil(
                    diameter, length, n, wire_diameter, color, 0
                )

            # 显示网格
            if self.viewer and self.viewer.plotter and mesh is not None:
                self.viewer.plotter.clear()
                self.viewer.plotter.add_mesh(
                    mesh,
                    color=color,
                    metallic=0.5,
                    roughness=0.5,
                    lighting=True
                )

                # 添加网格
                self.viewer.plotter.show_grid(
                    color='gray',
                    show_xaxis=True,
                    show_yaxis=True,
                    show_zaxis=True
                )

                # 添加坐标轴
                self.viewer.plotter.add_axes(
                    line_width=3,
                    color='white',
                    x_color='red',
                    y_color='green',
                    z_color='blue'
                )

                self.viewer.plotter.reset_camera()
                self.viewer.plotter.render()
        except Exception as e:
            print(f"Error in show_default_coil: {e}")

    def update_3d_preview(self, mesh):
        """更新3D预览"""
        try:
            if self.viewer and self.viewer.plotter and mesh is not None:
                # 获取当前材料
                params = self.get_parameters()
                color = self.get_material_color(params['material'])

                self.viewer.plotter.clear()
                self.viewer.plotter.add_mesh(
                    mesh,
                    color=color,
                    metallic=0.5,
                    roughness=0.5,
                    lighting=True
                )

                # 添加网格
                self.viewer.plotter.show_grid(
                    color='gray',
                    show_xaxis=True,
                    show_yaxis=True,
                    show_zaxis=True
                )

                # 添加坐标轴
                self.viewer.plotter.add_axes(
                    line_width=3,
                    color='white',
                    x_color='red',
                    y_color='green',
                    z_color='blue'
                )

                self.viewer.plotter.reset_camera()
                self.viewer.plotter.render()
        except Exception as e:
            print(f"Error in update_3d_preview: {e}")

    def retranslate_ui(self):
        """重新翻译UI文本（语言切换时调用）"""
        # 更新标题
        if self.coil_id == "TX":
            self.title = tr("tx_coil")
        else:
            self.title = tr("rx_coil")

        # 更新组合框
        self.coil_type_combo.blockSignals(True)
        current_type_idx = self.coil_type_combo.currentIndex()
        self.coil_type_combo.clear()
        self.coil_type_combo.addItems([tr("spiral"), tr("solenoid")])
        self.coil_type_combo.setCurrentIndex(current_type_idx)
        self.coil_type_combo.blockSignals(False)

        self.material_combo.blockSignals(True)
        current_material_idx = self.material_combo.currentIndex()
        self.material_combo.clear()
        self.material_combo.addItems([
            tr("material_pcb"),
            tr("material_wire"),
            tr("material_tube"),
            tr("material_litz")
        ])
        self.material_combo.setCurrentIndex(current_material_idx)
        self.material_combo.blockSignals(False)

        # 需要完全重新创建参数输入框以更新标签
        self.update_parameter_inputs()
