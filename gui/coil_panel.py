"""
当前正式版线圈参数面板（TX 或 RX）。
改进：参数改变时实时更新3D预览
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QComboBox, QPushButton,
                             QGroupBox, QScrollArea, QMessageBox, QSplitter,
                             QToolButton)
from PyQt6.QtCore import pyqtSignal, Qt, QLocale
from PyQt6.QtGui import QDoubleValidator, QIntValidator
from core.language import tr
from core.parameter_model import ValidationResult, validate_and_convert_coil


class CoilPanel(QWidget):
    """线圈参数面板；可选保留旧的单线圈 3D 预览。"""

    params_changed = pyqtSignal()
    critical_changed = pyqtSignal()  # 线圈类型/材料改变时发射，强制重新计算
    sync_requested = pyqtSignal()

    _MEASUREMENT_KEYS = (
        "R_override",
        "R_override_frequency",
        "R_override_temperature_c",
        "measured_srf",
    )

    def __init__(self, title: str, coil_id: str = "TX", show_preview: bool = True):
        super().__init__()
        self.title = title
        self.coil_id = coil_id
        self.show_preview = show_preview
        self.input_widgets = {}
        self.last_validation = ValidationResult()
        self._last_dialog_signature = None
        self._working_frequency_provider = None
        self._measurement_frequency_auto = False
        self._measurement_temperature_auto = False
        self.viewer = None  # 3D查看器将在init_ui中创建
        self.preview_label = None
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # 标题和单向同步按钮。按钮只发出请求，复制方向由主窗口统一处理。
        title_layout = QHBoxLayout()
        title_layout.addStretch()
        self.title_label = QLabel(f"<h2>{self.title}</h2>")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(self.title_label)
        self.sync_button = QPushButton()
        self.sync_button.setObjectName("syncParametersButton")
        self.sync_button.clicked.connect(
            lambda _checked=False: self.sync_requested.emit()
        )
        self._update_sync_button_text()
        title_layout.addWidget(self.sync_button)
        title_layout.addStretch()
        layout.addLayout(title_layout)

        splitter = None
        if self.show_preview:
            # 兼容旧的独立面板用法；正式 V0.10 主窗口改用一个共享双线圈预览。
            splitter = QSplitter(Qt.Orientation.Vertical)
            preview_widget = QWidget()
            preview_layout = QVBoxLayout(preview_widget)
            preview_layout.setContentsMargins(0, 0, 0, 0)

            self.preview_label = QLabel(f"<b>{tr('preview_3d')}</b>")
            self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            preview_layout.addWidget(self.preview_label)

            from gui.viewer_3d import Viewer3D
            self.viewer = Viewer3D()
            preview_layout.addWidget(self.viewer)

            from PyQt6.QtWidgets import QApplication
            QApplication.processEvents()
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
        self.form_group = QGroupBox(tr("coil_type"))
        form_layout = QVBoxLayout(self.form_group)

        self.coil_type_combo = QComboBox()
        self.coil_type_combo.addItems([tr("spiral"), tr("solenoid")])
        self.coil_type_combo.currentTextChanged.connect(self.on_coil_type_changed)
        form_layout.addWidget(self.coil_type_combo)

        scroll_layout.addWidget(self.form_group)

        # 线圈材料选择
        self.material_group = QGroupBox(tr("coil_material"))
        material_layout = QVBoxLayout(self.material_group)

        self.material_combo = QComboBox()
        self.material_combo.currentTextChanged.connect(self.on_material_changed)
        material_layout.addWidget(self.material_combo)

        scroll_layout.addWidget(self.material_group)

        # 普通模式由几何类型自动选择模型，不提供手动公式入口。

        # 参数输入区域
        self.params_group = QGroupBox(tr("coil_params"))
        self.params_layout = QFormLayout(self.params_group)
        self.params_layout.setSpacing(8)

        scroll_layout.addWidget(self.params_group)

        self.validation_label = QLabel()
        self.validation_label.setObjectName("validationBanner")
        self.validation_label.setWordWrap(True)
        self.validation_label.hide()
        scroll_layout.addWidget(self.validation_label)

        # 普通用户只看到实测交流电阻；测量条件和 SRF 收进折叠区域。
        self.override_group = QGroupBox(tr("confidence_resistance"))
        override_layout = QVBoxLayout(self.override_group)
        override_main_form = QFormLayout()

        self.r_override_input = self.create_input_with_info(
            "R_override", tr("override_resistance"), tr("unit_ohm")
        )
        self.r_override_input['input'].setPlaceholderText(tr("placeholder_resistance"))
        # 自动默认值必须先填入，再进行整组校验和发出参数变化信号。
        self.r_override_input['input'].textChanged.disconnect(self.on_param_changed)
        self.r_override_input['input'].textChanged.connect(
            self._on_measured_resistance_changed
        )
        self.r_override_input['input'].textChanged.connect(self.on_param_changed)
        override_main_form.addRow(
            self.r_override_input['row_label'], self.r_override_input['row_widget']
        )
        override_layout.addLayout(override_main_form)

        self.measurement_more_button = QToolButton()
        self.measurement_more_button.setCheckable(True)
        self.measurement_more_button.setChecked(False)
        self.measurement_more_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self.measurement_more_button.setArrowType(Qt.ArrowType.RightArrow)
        self.measurement_more_button.setText(tr("more_measurement_params"))
        self.measurement_more_button.toggled.connect(self._toggle_measurement_more)
        override_layout.addWidget(self.measurement_more_button)

        self.measurement_more_widget = QWidget()
        measurement_more_layout = QFormLayout(self.measurement_more_widget)
        measurement_more_layout.setContentsMargins(12, 0, 0, 0)

        self.r_override_frequency_input = self.create_input_with_info(
            "R_override_frequency", tr("override_frequency"), tr("unit_mhz")
        )
        self.r_override_frequency_input['input'].setPlaceholderText(
            tr("placeholder_measurement_frequency")
        )
        measurement_more_layout.addRow(
            self.r_override_frequency_input['row_label'],
            self.r_override_frequency_input['row_widget'],
        )

        self.r_override_temperature_input = self.create_input_with_info(
            "R_override_temperature_c",
            tr("override_temperature"),
            tr("unit_celsius"),
            "temperature",
        )
        self.r_override_temperature_input['input'].setPlaceholderText(
            tr("placeholder_measurement_temperature")
        )
        measurement_more_layout.addRow(
            self.r_override_temperature_input['row_label'],
            self.r_override_temperature_input['row_widget'],
        )

        self.measured_srf_input = self.create_input_with_info(
            "measured_srf", tr("measured_srf"), tr("unit_mhz")
        )
        self.measured_srf_input['input'].setPlaceholderText(tr("placeholder_measured_srf"))
        measurement_more_layout.addRow(
            self.measured_srf_input['row_label'],
            self.measured_srf_input['row_widget'],
        )
        self.r_override_frequency_input['input'].textEdited.connect(
            lambda _text: self._mark_measurement_default_manual("frequency")
        )
        self.r_override_temperature_input['input'].textEdited.connect(
            lambda _text: self._mark_measurement_default_manual("temperature")
        )
        self.measurement_more_widget.hide()
        override_layout.addWidget(self.measurement_more_widget)

        self.derived_params_button = QToolButton()
        self.derived_params_button.setCheckable(True)
        self.derived_params_button.setChecked(False)
        self.derived_params_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self.derived_params_button.setArrowType(Qt.ArrowType.RightArrow)
        self.derived_params_button.setText(tr("view_derived_params"))
        self.derived_params_button.toggled.connect(self._toggle_derived_params)
        override_layout.addWidget(self.derived_params_button)

        self.derived_params_widget = QWidget()
        derived_params_layout = QFormLayout(self.derived_params_widget)
        derived_params_layout.setContentsMargins(12, 0, 0, 0)
        self.derived_value_labels = {}
        derived_rows = (
            ("outer_diameter_mm", "outer_diameter", "unit_mm"),
            ("inner_radius_mm", "inner_clear_radius", "unit_mm"),
            ("inner_diameter_mm", "inner_diameter", "unit_mm"),
            ("average_diameter_mm", "average_diameter", "unit_mm"),
            ("center_pitch_mm", "center_pitch", "unit_mm"),
            ("fill_ratio", "fill_ratio", "unit_dimensionless"),
            ("turn_length_mm", "derived_conductor_length", "unit_mm"),
        )
        for value_key, label_key, unit_key in derived_rows:
            row_label = QLabel(tr(label_key) + ":")
            value_label = QLabel("--")
            value_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            value_label.setProperty("secondaryText", True)
            derived_params_layout.addRow(row_label, value_label)
            self.derived_value_labels[value_key] = {
                "row_label": row_label,
                "value_label": value_label,
                "label_key": label_key,
                "unit_key": unit_key,
            }
        self.derived_params_widget.hide()
        override_layout.addWidget(self.derived_params_widget)

        scroll_layout.addWidget(self.override_group)

        scroll_layout.addStretch()

        scroll.setWidget(scroll_content)
        params_layout.addWidget(scroll)

        if splitter is not None:
            splitter.addWidget(params_widget)
            splitter.setSizes([400, 600])
            layout.addWidget(splitter)
        else:
            layout.addWidget(params_widget)

        # 初始化材料选项（螺线管不支持PCB）
        self.update_material_options()

        # 初始化参数输入
        self.update_parameter_inputs()

        if self.show_preview:
            self.show_default_coil()

    def set_working_frequency_provider(self, provider):
        """设置工程单位 MHz 的工作频率提供器，供实测点自动快照使用。"""
        self._working_frequency_provider = provider

    def _update_sync_button_text(self) -> None:
        """按面板身份更新同步按钮及其明确的复制方向说明。"""
        if self.coil_id == "TX":
            self.sync_button.setText(tr("sync_rx_parameters"))
            self.sync_button.setToolTip(tr("sync_rx_parameters_tooltip"))
        else:
            self.sync_button.setText(tr("sync_tx_parameters"))
            self.sync_button.setToolTip(tr("sync_tx_parameters_tooltip"))

    def copy_design_parameters_to(self, target_panel: "CoilPanel") -> None:
        """复制当前设计参数到目标面板，并保留目标线圈自己的实测数据。"""
        source_params = self.get_parameters()
        target_params = target_panel.get_parameters()
        for key in self._MEASUREMENT_KEYS:
            source_params[key] = target_params.get(key)
        target_panel.load_parameters(source_params)

    def _set_measurement_text(self, widget_dict: dict, value: float) -> None:
        widget = widget_dict['input']
        widget.blockSignals(True)
        widget.setText(f"{float(value):g}")
        widget.blockSignals(False)

    def ensure_measurement_defaults(self) -> None:
        """首次填写实测 R 时复制当前 f/T；复制后不再随工作点变化。"""
        if not self.r_override_input['input'].text().strip():
            return
        frequency_widget = self.r_override_frequency_input['input']
        if not frequency_widget.text().strip() and self._working_frequency_provider:
            frequency_mhz = self._working_frequency_provider()
            if frequency_mhz is not None and float(frequency_mhz) > 0:
                self._set_measurement_text(
                    self.r_override_frequency_input, float(frequency_mhz)
                )
                self._measurement_frequency_auto = True

        temperature_widget = self.input_widgets.get("temperature_c", {}).get("input")
        if (
            not self.r_override_temperature_input['input'].text().strip()
            and temperature_widget is not None
            and temperature_widget.text().strip()
        ):
            try:
                temperature_c = float(temperature_widget.text())
            except ValueError:
                temperature_c = None
            if temperature_c is not None:
                self._set_measurement_text(
                    self.r_override_temperature_input, temperature_c
                )
                self._measurement_temperature_auto = True

    def _on_measured_resistance_changed(self, text: str) -> None:
        if text.strip():
            self.ensure_measurement_defaults()
            return
        # 测量频率/温度依附于这个电阻点；清除 R 时同步清除，SRF 保持独立。
        for widget_dict in (
            self.r_override_frequency_input,
            self.r_override_temperature_input,
        ):
            widget_dict['input'].blockSignals(True)
            widget_dict['input'].clear()
            widget_dict['input'].blockSignals(False)
        self._measurement_frequency_auto = False
        self._measurement_temperature_auto = False

    def _mark_measurement_default_manual(self, field: str) -> None:
        if field == "frequency":
            self._measurement_frequency_auto = False
        elif field == "temperature":
            self._measurement_temperature_auto = False

    def _toggle_measurement_more(self, expanded: bool) -> None:
        self.measurement_more_widget.setVisible(expanded)
        self.measurement_more_button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )

    def _toggle_derived_params(self, expanded: bool) -> None:
        is_planar = self.coil_type_combo.currentIndex() == 0
        self.derived_params_widget.setVisible(expanded and is_planar)
        self.derived_params_button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )

    def _update_derived_values(self, si_params: dict | None = None) -> None:
        geometry = (si_params or {}).get("derived_geometry", {})
        for value_key, widget_info in self.derived_value_labels.items():
            value = geometry.get(value_key)
            if value is None:
                widget_info["value_label"].setText("--")
                continue
            unit_key = widget_info["unit_key"]
            if value_key == "fill_ratio":
                value_text = f"{float(value):.6f}"
            else:
                value_text = f"{float(value):.3f}"
            unit_text = tr(unit_key)
            widget_info["value_label"].setText(
                f"{value_text} {unit_text}" if unit_text else value_text
            )

    def update_material_options(self):
        """
        根据线圈类型更新可选材料列表
        螺线管(solenoid)不支持PCB材料（PCB是平面工艺，无法卷制成螺线管），从下拉框中移除
        """
        coil_type = self.coil_type_combo.currentText()
        coil_type_key = "spiral" if coil_type == tr("spiral") else "solenoid"

        # 记住之前选中的材料，尽量保留选择
        previous_material = self.material_combo.currentData()

        all_materials = [
            (tr("material_pcb"), "PCB"),
            (tr("material_wire"), "铜线"),
            (tr("material_tube"), "铜管"),
            (tr("material_litz"), "利兹线"),
        ]

        if coil_type_key == "solenoid":
            available_materials = [item for item in all_materials if item[1] != "PCB"]
        else:
            available_materials = all_materials

        self.material_combo.blockSignals(True)
        self.material_combo.clear()
        for label, code in available_materials:
            self.material_combo.addItem(label, code)

        previous_index = self.material_combo.findData(previous_material)
        self.material_combo.setCurrentIndex(previous_index if previous_index >= 0 else 0)
        self.material_combo.blockSignals(False)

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
            validator.setLocale(QLocale.c())
            input_widget.setValidator(validator)
        elif validator_type == 'temperature':
            validator = QDoubleValidator(-50.0, 250.0, 2)
            validator.setNotation(QDoubleValidator.Notation.StandardNotation)
            validator.setLocale(QLocale.c())
            input_widget.setValidator(validator)
        elif validator_type == 'int':
            validator = QIntValidator(1, 999999)
            input_widget.setValidator(validator)
        elif validator_type == 'turns':
            # 平面圆形线圈允许小数匝（例如 5.5 匝）；使用 C locale
            # 固定小数点为“.”，避免系统区域设置导致输入被拒绝。
            validator = QDoubleValidator(0.001, 999999.0, 6)
            validator.setNotation(QDoubleValidator.Notation.StandardNotation)
            validator.setLocale(QLocale.c())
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

        warning_label = QLabel("⚠")
        warning_label.setStyleSheet("color: #ff5c5c; font-size: 16px; font-weight: bold;")
        warning_label.setToolTip(tr("validation_issues"))
        warning_label.hide()
        row_layout.addWidget(warning_label)
        row_layout.addWidget(info_btn)

        row_label = QLabel(f"{label}:")

        return {
            'key': param_key,
            'row_label': row_label,
            'row_widget': row_widget,
            'input': input_widget,
            'button': info_btn,
            'warning': warning_label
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

        # 默认值均满足制造几何关系，避免程序启动时产生冲突。
        if coil_type_key == "spiral":
            inputs = [
                ('outer_radius', tr('outer_radius'), tr('unit_mm'), 'double', '45'),
                ('n', tr('turns'), tr('unit_turns'), 'turns', '10'),
            ]

            if material_key == "PCB":
                inputs.extend([
                    ('width', tr('trace_width'), tr('unit_mm'), 'double', '1.1'),
                    ('spacing', tr('trace_spacing'), tr('unit_mm'), 'double', '1.0'),
                    ('thickness', tr('copper_thickness'), tr('unit_mm'), 'double', '0.035'),
                ])
            elif material_key == "铜线":
                inputs.extend([
                    ('wire_diameter', tr('wire_diameter'), tr('unit_mm'), 'double', '1.1'),
                    ('spacing', tr('trace_spacing'), tr('unit_mm'), 'double', '1.0'),
                ])
            elif material_key == "铜管":
                inputs.extend([
                    ('tube_outer_diameter', tr('tube_outer_diameter'), tr('unit_mm'), 'double', '1.1'),
                    ('tube_wall_thickness', tr('tube_wall_thickness'), tr('unit_mm'), 'double', '0.3'),
                    ('spacing', tr('trace_spacing'), tr('unit_mm'), 'double', '1.0'),
                ])
            else:  # 利兹线
                inputs.extend([
                    ('bundle_diameter', tr('bundle_diameter'), tr('unit_mm'), 'double', '1.1'),
                    ('spacing', tr('trace_spacing'), tr('unit_mm'), 'double', '1.0'),
                    ('n_strands', tr('strand_count'), tr('unit_strands'), 'int', '100'),
                    ('d_strand', tr('strand_diameter'), tr('unit_mm'), 'double', '0.08'),
                    ('twist_pitch', tr('twist_pitch'), tr('unit_mm'), 'double', '25'),
                    ('length_factor', tr('length_factor'), tr('unit_dimensionless'), 'double', '1.08'),
                ])

        else:  # 螺线管
            inputs = [
                ('diameter', tr('coil_diameter'), tr('unit_mm'), 'double', '50'),
                ('length', tr('coil_length'), tr('unit_mm'), 'double', '39'),
                ('n', tr('turns'), tr('unit_turns'), 'int', '20'),
                ('pitch', tr('axial_pitch'), tr('unit_mm'), 'double', '2'),
            ]

            if material_key == "利兹线":
                inputs.extend([
                    ('bundle_diameter', tr('bundle_diameter'), tr('unit_mm'), 'double', '1.0'),
                    ('n_strands', tr('strand_count'), tr('unit_strands'), 'int', '100'),
                    ('d_strand', tr('strand_diameter'), tr('unit_mm'), 'double', '0.08'),
                    ('twist_pitch', tr('twist_pitch'), tr('unit_mm'), 'double', '25'),
                    ('length_factor', tr('length_factor'), tr('unit_dimensionless'), 'double', '1.08'),
                ])
            elif material_key == "铜管":
                inputs.extend([
                    ('tube_outer_diameter', tr('tube_outer_diameter'), tr('unit_mm'), 'double', '1.0'),
                    ('tube_wall_thickness', tr('tube_wall_thickness'), tr('unit_mm'), 'double', '0.2'),
                ])
            else:
                inputs.append(('wire_diameter', tr('wire_diameter'), tr('unit_mm'), 'double', '1.0'))

        inputs.extend([
            ('temperature_c', tr('temperature'), tr('unit_celsius'), 'temperature', '20'),
            ('lead_length', tr('lead_length'), tr('unit_mm'), 'double', '0'),
        ])

        # 创建并添加输入框
        for param_key, label, unit, val_type, default_val in inputs:
            widget_dict = self.create_input_with_info(param_key, label, unit, val_type)
            # 阻塞信号，避免setText触发不必要的更新
            widget_dict['input'].blockSignals(True)
            widget_dict['input'].setText(default_val)
            widget_dict['input'].blockSignals(False)

            self.params_layout.addRow(widget_dict['row_label'],
                                     widget_dict['row_widget'])
            self.input_widgets[param_key] = widget_dict

        self.winding_direction_combo = QComboBox()
        self.winding_direction_combo.addItem(tr("winding_clockwise"), 1)
        self.winding_direction_combo.addItem(tr("winding_counterclockwise"), -1)
        self.winding_direction_combo.currentIndexChanged.connect(self.on_param_changed)
        winding_widget = QWidget()
        winding_layout = QHBoxLayout(winding_widget)
        winding_layout.setContentsMargins(0, 0, 0, 0)
        winding_layout.addWidget(self.winding_direction_combo)
        winding_warning = QLabel("⚠")
        winding_warning.setStyleSheet("color: #ff5c5c; font-size: 16px; font-weight: bold;")
        winding_warning.hide()
        winding_layout.addWidget(winding_warning)
        self.params_layout.addRow(QLabel(tr("winding_direction") + ":"), winding_widget)
        self.input_widgets["winding_direction"] = {
            "input": self.winding_direction_combo,
            "warning": winding_warning,
        }

        self.derived_params_button.setVisible(coil_type_key == "spiral")
        self.derived_params_widget.setVisible(
            coil_type_key == "spiral" and self.derived_params_button.isChecked()
        )

        self.validate_inputs(show_dialog=False)

    def on_coil_type_changed(self):
        """线圈类型改变"""
        try:
            self.update_material_options()  # 螺线管不支持PCB，需先刷新材料列表
            self.update_parameter_inputs()
            self.refresh_3d_preview()
            self.critical_changed.emit()  # 发射critical信号，强制计算
        except Exception as e:
            print(f"Error in on_coil_type_changed: {e}")

    def on_material_changed(self):
        """材料改变"""
        try:
            self.update_parameter_inputs()
            self.refresh_3d_preview()
            self.critical_changed.emit()  # 发射critical信号，强制计算
        except Exception as e:
            print(f"Error in on_material_changed: {e}")

    def on_param_changed(self):
        """参数改变时实时更新 3D 预览。"""
        try:
            validation = self.validate_inputs(show_dialog=False)
            if validation.valid:
                self.refresh_3d_preview()
            self.params_changed.emit()
        except Exception as e:
            print(f"Error in on_param_changed: {e}")

    def _collect_display_parameters(self) -> dict:
        """收集界面工程单位参数，不进行单位换算。"""
        coil_type = 'spiral' if self.coil_type_combo.currentIndex() == 0 else 'solenoid'
        material = self.material_combo.currentData()
        params = {
            "coil_type": coil_type,
            "material": material,
            "winding_direction": self.winding_direction_combo.currentData(),
        }
        for key, widget_dict in self.input_widgets.items():
            if key == "winding_direction":
                continue
            widget = widget_dict["input"]
            text = widget.text().strip()
            if not text:
                params[key] = None
                continue
            try:
                params[key] = int(text) if key == "n_strands" else float(text)
            except ValueError:
                # 保留无效原文，让校验器显示错误，不能把非数字静默当成空白。
                params[key] = text

        measured_text = self.r_override_input['input'].text().strip()
        if measured_text:
            self.ensure_measurement_defaults()
        try:
            params['R_override'] = float(measured_text) if measured_text else None
        except ValueError:
            params['R_override'] = measured_text
        for key, widget_dict in (
            ("R_override_frequency", self.r_override_frequency_input),
            ("R_override_temperature_c", self.r_override_temperature_input),
            ("measured_srf", self.measured_srf_input),
        ):
            text = widget_dict['input'].text().strip()
            try:
                params[key] = float(text) if text else None
            except ValueError:
                params[key] = text
        return params

    def validate_inputs(
        self,
        show_dialog: bool = False,
        extra_issues=(),
    ) -> ValidationResult:
        """即时显示参数冲突；需要时弹出汇总警告。"""
        base_result = validate_and_convert_coil(self._collect_display_parameters())
        combined_issues = list(base_result.issues) + list(extra_issues)
        result = ValidationResult(
            si_params=base_result.si_params if not combined_issues else {},
            issues=combined_issues,
        )
        self.last_validation = result

        for widget_dict in self.input_widgets.values():
            widget = widget_dict.get("input")
            warning = widget_dict.get("warning")
            if widget is not None:
                widget.setStyleSheet("")
                widget.setToolTip("")
            if warning is not None:
                warning.hide()
                warning.setToolTip(tr("validation_issues"))
        measurement_widgets = {
            "R_override": self.r_override_input,
            "R_override_frequency": self.r_override_frequency_input,
            "R_override_temperature_c": self.r_override_temperature_input,
            "measured_srf": self.measured_srf_input,
        }
        for widget_dict in measurement_widgets.values():
            widget_dict['input'].setStyleSheet("")
            widget_dict['input'].setToolTip("")
            widget_dict['warning'].hide()

        if result.valid:
            self._update_derived_values(result.si_params)
            self.validation_label.clear()
            self.validation_label.hide()
            self._last_dialog_signature = None
            return result

        self._update_derived_values(None)

        from core.language import Language
        language = Language.current
        field_messages: dict[str, list[str]] = {}
        messages: list[str] = []
        for issue in result.issues:
            message = issue.message(language)
            messages.append(message)
            for field in issue.fields:
                field_messages.setdefault(field, []).append(message)

        for field, field_issue_messages in field_messages.items():
            widget_dict = measurement_widgets.get(field) or self.input_widgets.get(field)
            if not widget_dict:
                continue
            widget = widget_dict.get("input")
            warning = widget_dict.get("warning")
            tooltip = "\n".join(field_issue_messages)
            if widget is not None:
                widget.setStyleSheet(
                    "border: 2px solid #ff4d4f; background-color: #4a1f1f; color: white;"
                )
                widget.setToolTip(tooltip)
            if warning is not None:
                warning.setToolTip(tooltip)
                warning.show()

        title = f"⚠ {tr('validation_issues')}"
        summary = title + "\n• " + "\n• ".join(messages)
        self.validation_label.setText(summary)
        self.validation_label.show()

        signature = tuple((issue.code, issue.fields, issue.message(language)) for issue in result.issues)
        if show_dialog and signature != self._last_dialog_signature:
            QMessageBox.warning(
                self,
                tr("validation_issues"),
                tr("fix_issues_before_calculation") + "\n\n• " + "\n• ".join(messages),
            )
            self._last_dialog_signature = signature
        return result

    def get_si_parameters(self, show_dialog: bool = False) -> dict | None:
        """返回经校验的 SI 参数；无效时返回 None。"""
        result = self.validate_inputs(show_dialog=show_dialog)
        return result.si_params if result.valid else None

    def refresh_3d_preview(self):
        """刷新 3D 预览。"""
        if self.viewer is None:
            return
        try:
            from core.visualizer import CoilVisualizer

            # 获取当前参数
            params = self.get_parameters()

            # 根据材料选择颜色
            color = self.get_material_color(params['material'])

            # 所有预览统一走同一个几何入口，避免独立窗口与 TX/RX 总览产生差异。
            mesh = CoilVisualizer.create_mesh_from_params(params, color, 0.0)

            # 更新3D显示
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

                # 添加尺寸标注
                CoilVisualizer.add_dimension_annotations(
                    self.viewer.plotter, params['coil_type'], params
                )

                self.viewer.plotter.reset_camera()
                self.viewer.plotter.render()
        except Exception as e:
            print(f"Error in refresh_3d_preview: {e}")

    def show_parameter_info(self, param_key: str):
        """显示参数信息对话框"""
        from core.calculator import CoilCalculator

        info = CoilCalculator.get_parameter_info(param_key)

        msg = QMessageBox(self)
        msg.setWindowTitle(f"{tr('info_title')} - {info['name']}")
        msg.setIcon(QMessageBox.Icon.Information)

        text = f"<h3>{info['name']}</h3>"
        if info.get('formula_source'):
            text += f"<p style='color:#8ab4f8;'><b>{info['formula_source']}</b></p>"
        if info['unit']:
            text += f"<p><b>{tr('info_unit')}：</b>{info['unit']}</p>"
        text += f"<p><b>{tr('info_description')}：</b>{info['description']}</p>"
        if info['formula']:
            text += f"<p><b>{tr('info_formula')}：</b></p><pre>{info['formula']}</pre>"

        msg.setText(text)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    def get_parameters(self) -> dict:
        """获取界面工程单位参数，用于项目保存和 3D 显示。"""
        params = self._collect_display_parameters()
        validation = validate_and_convert_coil(params)
        geometry = validation.si_params.get("derived_geometry", {})
        if validation.valid and geometry:
            # 兼容当前 3D 与旧项目字段；这些值均由四项主动约束推算，不可编辑。
            params["d_out"] = geometry["outer_diameter_mm"]
            params["d_in"] = geometry["inner_diameter_mm"]
            params["derived_geometry"] = dict(geometry)
        return params

    def load_parameters(self, params: dict):
        """从字典加载参数"""
        # 设置线圈类型
        self.coil_type_combo.blockSignals(True)
        if params.get('coil_type') == 'spiral':
            self.coil_type_combo.setCurrentText(tr("spiral"))
        else:
            self.coil_type_combo.setCurrentText(tr("solenoid"))
        self.coil_type_combo.blockSignals(False)
        self.update_material_options()

        # 设置材料
        self.material_combo.blockSignals(True)
        material_index = self.material_combo.findData(params.get('material'))
        self.material_combo.setCurrentIndex(material_index)
        self.material_combo.blockSignals(False)

        # 更新输入框（触发update_parameter_inputs）
        self.update_parameter_inputs()

        # 设置所有参数值
        for key, widget_dict in self.input_widgets.items():
            if key == "winding_direction":
                continue
            source_key = key
            if key == "outer_radius" and key not in params and params.get("d_out") is not None:
                width_field = {
                    "PCB": "width",
                    "铜线": "wire_diameter",
                    "铜管": "tube_outer_diameter",
                    "利兹线": "bundle_diameter",
                }.get(params.get("material"))
                width_value = params.get(width_field) if width_field else None
                if width_value in (None, "") and params.get("wire_diameter") not in (None, ""):
                    # 旧铜管项目曾把外径保存在 wire_diameter。
                    width_value = params["wire_diameter"]
                widget_dict['input'].blockSignals(True)
                if width_value in (None, ""):
                    # 不能在缺少导体尺寸时猜测中心线位置。
                    widget_dict['input'].clear()
                else:
                    outer_center_mm = (
                        float(params["d_out"]) / 2.0 - float(width_value) / 2.0
                    )
                    widget_dict['input'].setText(str(outer_center_mm))
                widget_dict['input'].blockSignals(False)
                continue
            # 旧 V1.0 项目曾将铜管外径保存为 wire_diameter。
            if key == "tube_outer_diameter" and key not in params and "wire_diameter" in params:
                source_key = "wire_diameter"
            if source_key in params and params[source_key] is not None:
                widget_dict['input'].blockSignals(True)
                widget_dict['input'].setText(str(params[source_key]))
                widget_dict['input'].blockSignals(False)
            else:
                # 新增参数无法从旧文件可靠推断，留空并由校验器明确提示。
                widget_dict['input'].blockSignals(True)
                widget_dict['input'].clear()
                widget_dict['input'].blockSignals(False)

        if "winding_direction" in params:
            direction = int(params["winding_direction"])
            direction_index = self.winding_direction_combo.findData(direction)
            self.winding_direction_combo.blockSignals(True)
            self.winding_direction_combo.setCurrentIndex(direction_index)
            self.winding_direction_combo.blockSignals(False)
        else:
            # 旧项目没有绕向信息，不能静默假定为顺时针。
            self.winding_direction_combo.blockSignals(True)
            self.winding_direction_combo.setCurrentIndex(-1)
            self.winding_direction_combo.blockSignals(False)

        # 设置校准测量和实测 SRF；旧项目只有 R 时由 V0.10 UI 补入当前 f/T。
        self._measurement_frequency_auto = False
        self._measurement_temperature_auto = False
        measurement_widgets = {
            "R_override": self.r_override_input,
            "R_override_frequency": self.r_override_frequency_input,
            "R_override_temperature_c": self.r_override_temperature_input,
            "measured_srf": self.measured_srf_input,
        }
        for key, widget_dict in measurement_widgets.items():
            widget_dict['input'].blockSignals(True)
            if params.get(key) is None:
                widget_dict['input'].clear()
            else:
                widget_dict['input'].setText(str(params[key]))
            widget_dict['input'].blockSignals(False)

        self.ensure_measurement_defaults()
        self.validate_inputs(show_dialog=False)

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
        if self.viewer is not None:
            self.refresh_3d_preview()

    def update_3d_preview(self, mesh):
        """更新3D预览（保留接口兼容性）"""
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
        saved_params = self._collect_display_parameters()
        # 更新标题
        if self.coil_id == "TX":
            self.title = tr("tx_coil")
        else:
            self.title = tr("rx_coil")
        self.title_label.setText(f"<h2>{self.title}</h2>")
        self._update_sync_button_text()

        if self.preview_label is not None:
            self.preview_label.setText(f"<b>{tr('preview_3d')}</b>")

        # 更新GroupBox标题
        self.form_group.setTitle(tr("coil_type"))
        self.material_group.setTitle(tr("coil_material"))
        self.params_group.setTitle(tr("coil_params"))
        self.override_group.setTitle(tr("confidence_resistance"))
        self.measurement_more_button.setText(tr("more_measurement_params"))
        self.derived_params_button.setText(tr("view_derived_params"))
        for widget_info in self.derived_value_labels.values():
            widget_info["row_label"].setText(tr(widget_info["label_key"]) + ":")

        # 更新校准测量标签和占位符
        self.r_override_input['row_label'].setText(tr("override_resistance") + ":")
        self.r_override_input['input'].setPlaceholderText(tr("placeholder_resistance"))
        self.r_override_frequency_input['row_label'].setText(tr("override_frequency") + ":")
        self.r_override_frequency_input['input'].setPlaceholderText(
            tr("placeholder_measurement_frequency")
        )
        self.r_override_temperature_input['row_label'].setText(tr("override_temperature") + ":")
        self.r_override_temperature_input['input'].setPlaceholderText(
            tr("placeholder_measurement_temperature")
        )
        self.measured_srf_input['row_label'].setText(tr("measured_srf") + ":")
        self.measured_srf_input['input'].setPlaceholderText(tr("placeholder_measured_srf"))

        # 更新组合框
        self.coil_type_combo.blockSignals(True)
        current_type_idx = self.coil_type_combo.currentIndex()
        self.coil_type_combo.clear()
        self.coil_type_combo.addItems([tr("spiral"), tr("solenoid")])
        self.coil_type_combo.setCurrentIndex(current_type_idx)
        self.coil_type_combo.blockSignals(False)

        # 重建翻译后的控件，并恢复用户原有输入，禁止语言切换覆盖参数。
        self.load_parameters(saved_params)
