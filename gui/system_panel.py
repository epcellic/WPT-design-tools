"""
系统参数与计算结果面板
改进：
1. 频率输入改为单一输入框 + 下拉快捷选择
2. 结果显示去掉白色边框，改为无边框透明背景
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QComboBox, QGroupBox,
                             QGridLayout, QPushButton, QScrollArea, QCheckBox,
                             QMessageBox, QDialog, QDialogButtonBox,
                             QPlainTextEdit)
from PyQt6.QtCore import (Qt, pyqtSignal, QPropertyAnimation, QEasingCurve,
                          pyqtProperty, QPointF, QRectF)
from PyQt6.QtGui import (QDoubleValidator, QFont, QPainter, QColor, QMouseEvent,
                         QPolygonF)
from core.language import tr
from core.parameter_model import ValidationResult, validate_and_convert_system


class SwitchButton(QCheckBox):
    """自定义滑块开关组件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 24)
        self._circle_position = 3

        self.animation = QPropertyAnimation(self, b"circle_position", self)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.setDuration(200)

        self.stateChanged.connect(self.on_state_changed)

    def on_state_changed(self, value):
        self.animation.stop()
        if value:  # Checked
            self.animation.setEndValue(27)
        else:  # Unchecked
            self.animation.setEndValue(3)
        self.animation.start()

    def mousePressEvent(self, event):
        """重写鼠标点击事件，使整个区域都可点击"""
        self.setChecked(not self.isChecked())
        event.accept()

    def getCirclePosition(self):
        return self._circle_position

    def setCirclePosition(self, pos):
        self._circle_position = pos
        self.update()

    # 定义Qt属性供动画使用
    circle_position = pyqtProperty(int, getCirclePosition, setCirclePosition)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 绘制背景轨道
        if self.isChecked():
            painter.setBrush(QColor("#0078d4"))
            painter.setPen(QColor("#0078d4"))
        else:
            painter.setBrush(QColor("#555"))
            painter.setPen(QColor("#777"))

        painter.drawRoundedRect(0, 0, self.width(), self.height(), 12, 12)

        # 绘制滑块
        painter.setBrush(QColor("#FFFFFF"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(self._circle_position), 3, 18, 18)


class ResultWarningButton(QPushButton):
    """不依赖系统符号字体，直接绘制黄色三角和感叹号。"""

    def __init__(self, parent=None):
        super().__init__("", parent)
        self.setObjectName("resultWarningButton")
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        triangle = QPolygonF([
            QPointF(self.width() / 2, 2.5),
            QPointF(2.5, self.height() - 3.0),
            QPointF(self.width() - 2.5, self.height() - 3.0),
        ])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f5b82e"))
        painter.drawPolygon(triangle)

        font = QFont("Arial", 10)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#382700"))
        painter.drawText(
            QRectF(0, 4, self.width(), self.height() - 6),
            Qt.AlignmentFlag.AlignCenter,
            "!",
        )


class ResistanceDetailsDialog(QDialog):
    """以只读文本展示一次计算的电阻采用值、模型分项和实测对比。"""

    def __init__(self, title: str, content: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(620, 560)
        layout = QVBoxLayout(self)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(content)
        layout.addWidget(text)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


class SystemPanel(QWidget):
    """系统参数与计算结果面板。"""

    params_changed = pyqtSignal()
    force_calculate = pyqtSignal()  # 点击计算按钮时发出

    def __init__(self):
        super().__init__()
        self.result_labels = {}
        self.result_name_labels = {}  # 保存结果名称标签以便翻译
        self.result_info_buttons = {}
        self.result_warning_buttons = {}
        self.result_warning_texts = {}
        self.result_source_labels = {}
        self.result_detail_buttons = {}
        self.last_validation = ValidationResult()
        self._last_dialog_signature = None
        self.auto_calc_enabled = False
        self.last_results = {}  # 最近一次计算结果，用于信息弹窗合理性检查
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # 标题
        self.title_label = QLabel(f"<h2>{tr('system_params')}</h2>")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        # 单一频率输入框 + 下拉快捷选择
        self.freq_group = QGroupBox(tr("working_frequency"))
        freq_layout = QVBoxLayout(self.freq_group)

        # 输入框 + 单位
        input_row = QWidget()
        input_layout = QHBoxLayout(input_row)
        input_layout.setContentsMargins(0, 0, 0, 0)

        self.freq_input = QLineEdit("6.78")
        self.freq_input.setPlaceholderText(tr("freq_placeholder"))
        validator = QDoubleValidator(0.001, 999.0, 3)
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.freq_input.setValidator(validator)
        self.freq_input.textChanged.connect(self.on_param_input_changed)

        self.freq_unit_label = QLabel(tr("unit_mhz"))
        input_layout.addWidget(self.freq_input, stretch=1)
        input_layout.addWidget(self.freq_unit_label)
        self.freq_warning_label = QLabel("⚠")
        self.freq_warning_label.setStyleSheet("color: #ff5c5c; font-size: 16px; font-weight: bold;")
        self.freq_warning_label.hide()
        input_layout.addWidget(self.freq_warning_label)

        freq_layout.addWidget(input_row)

        # 快捷频率选择下拉框
        self.freq_shortcuts_label = QLabel(tr("common_freq"))
        self.freq_shortcuts_label.setProperty("themeRole", "secondaryText")

        self.freq_shortcuts_combo = QComboBox()
        self.freq_shortcuts_combo.addItems([
            tr("select_common_freq"),
            "6.78 MHz",
            "13.56 MHz",
            "27.12 MHz",
            "40.68 MHz",
            "85 kHz",
            "125 kHz"
        ])
        self.freq_shortcuts_combo.setCurrentIndex(0)
        self.freq_shortcuts_combo.currentTextChanged.connect(self.on_freq_shortcut_selected)

        freq_layout.addWidget(self.freq_shortcuts_label)
        freq_layout.addWidget(self.freq_shortcuts_combo)

        scroll_layout.addWidget(self.freq_group)

        # 线圈间距
        self.distance_group = QGroupBox(tr("coil_distance"))
        distance_layout = QFormLayout(self.distance_group)

        self.distance_input = QLineEdit("50")
        distance_validator = QDoubleValidator(0.1, 999999.0, 2)
        distance_validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.distance_input.setValidator(distance_validator)
        self.distance_input.textChanged.connect(self.on_param_input_changed)

        distance_widget = QWidget()
        distance_hlayout = QHBoxLayout(distance_widget)
        distance_hlayout.setContentsMargins(0, 0, 0, 0)
        distance_hlayout.addWidget(self.distance_input)
        self.distance_unit_label = QLabel(tr("unit_mm"))
        distance_hlayout.addWidget(self.distance_unit_label)
        self.distance_warning_label = QLabel("⚠")
        self.distance_warning_label.setStyleSheet("color: #ff5c5c; font-size: 16px; font-weight: bold;")
        self.distance_warning_label.hide()
        distance_hlayout.addWidget(self.distance_warning_label)

        self.distance_label = QLabel(tr("distance") + ":")
        distance_layout.addRow(self.distance_label, distance_widget)

        scroll_layout.addWidget(self.distance_group)

        self.validation_label = QLabel()
        self.validation_label.setObjectName("validationBanner")
        self.validation_label.setWordWrap(True)
        self.validation_label.hide()
        scroll_layout.addWidget(self.validation_label)

        # 计算按钮
        self.calculate_btn = QPushButton(tr("btn_calculate"))
        self.calculate_btn.setMinimumHeight(35)
        self.calculate_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border: none;
                border-radius: 5px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QPushButton:disabled {
                background-color: #666666;
                color: #999999;
            }
        """)
        # 点击计算按钮时强制计算
        def on_calculate_clicked():
            print("=== Calculate button clicked ===")
            self.force_calculate.emit()
            print("=== force_calculate signal emitted ===")

        self.calculate_btn.clicked.connect(on_calculate_clicked)

        # 自动更新开关
        auto_update_widget = QWidget()
        auto_update_layout = QHBoxLayout(auto_update_widget)
        auto_update_layout.setContentsMargins(0, 0, 0, 0)

        auto_update_layout.addWidget(self.calculate_btn, stretch=1)

        # 自动更新标签
        self.auto_label = QLabel(tr("auto_update"))
        self.auto_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        auto_update_layout.addWidget(self.auto_label)

        # 创建自定义滑块开关
        self.auto_update_switch = SwitchButton()
        self.auto_update_switch.setChecked(False)  # 默认关闭
        self.auto_update_switch.toggled.connect(self.on_auto_update_changed)
        auto_update_layout.addWidget(self.auto_update_switch)

        scroll_layout.addWidget(auto_update_widget)

        scroll_layout.addSpacing(10)

        # 结果显示使用无边框透明背景
        # 计算结果 - TX
        self.tx_results_group = QGroupBox(tr("tx_results"))
        tx_results_layout = QGridLayout(self.tx_results_group)
        tx_results_layout.setSpacing(8)

        self.add_result_row(tx_results_layout, 0, "tx_inductance", "L1", "μH")
        self.add_result_row(tx_results_layout, 1, "tx_resistance", "R1", "Ω")
        self.add_result_row(tx_results_layout, 2, "tx_quality", "Q1", "")

        scroll_layout.addWidget(self.tx_results_group)

        # 计算结果 - RX
        self.rx_results_group = QGroupBox(tr("rx_results"))
        rx_results_layout = QGridLayout(self.rx_results_group)
        rx_results_layout.setSpacing(8)

        self.add_result_row(rx_results_layout, 0, "rx_inductance", "L2", "μH")
        self.add_result_row(rx_results_layout, 1, "rx_resistance", "R2", "Ω")
        self.add_result_row(rx_results_layout, 2, "rx_quality", "Q2", "")

        scroll_layout.addWidget(self.rx_results_group)

        # 计算结果 - 系统
        self.system_results_group = QGroupBox(tr("system_results"))
        system_results_layout = QGridLayout(self.system_results_group)
        system_results_layout.setSpacing(8)

        self.add_result_row(system_results_layout, 0, "mutual_inductance_m", "M", "μH")
        self.add_result_row(system_results_layout, 1, "coupling_k", "k", "")
        self.add_result_row(system_results_layout, 2, "max_eff_eta", "eta_max", "%")
        self.add_result_row(system_results_layout, 3, "optimal_load_r", "R_opt", "Ω")

        scroll_layout.addWidget(self.system_results_group)

        scroll_layout.addStretch()

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

    def add_result_row(self, grid_layout: QGridLayout, row: int,
                       label_key: str, key: str, unit: str):
        """
        添加支持国际化的结果显示行。

        参数：
            grid_layout: 网格布局
            row: 行索引
            label_key: 标签翻译键
            key: 结果键名
            unit: 单位
        """
        label = QLabel(f"{tr(label_key)}:")
        label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # 保存标签引用以便更新翻译
        self.result_name_labels[key] = {'label': label, 'key': label_key}

        value_label = QLabel("--")
        value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        value_label.setProperty("themeRole", "resultValue")

        # 设置等宽字体以便对齐
        font = QFont("Consolas, Courier New, monospace", 10)
        font.setBold(True)
        value_label.setFont(font)

        unit_label = QLabel(unit)
        unit_label.setMinimumWidth(40)

        source_label = QLabel()
        source_label.setProperty("themeRole", "secondaryText")
        source_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        source_label.hide()

        # 黄色三角仅显示当前结果对应的误差/可信度说明。
        warning_btn = ResultWarningButton()
        warning_btn.setToolTip(tr("result_warning_tooltip"))
        warning_btn.setAccessibleName(tr("result_warning_tooltip"))
        warning_btn.hide()
        warning_btn.clicked.connect(
            lambda checked=False, k=key, lk=label_key: self.show_result_warning(k, tr(lk))
        )

        # 方形信息按钮始终显示固定的公式和参数说明。
        info_btn = QPushButton("ℹ")
        info_btn.setFixedSize(24, 24)
        info_btn.setToolTip(tr("result_info_tooltip"))
        info_btn.setAccessibleName(tr("result_info_tooltip"))
        info_btn.clicked.connect(lambda checked=False, k=key, lk=label_key: self.show_result_info(k, tr(lk)))

        detail_btn = QPushButton(tr("result_details"))
        detail_btn.setToolTip(tr("result_details_tooltip"))
        detail_btn.setAccessibleName(tr("result_details_tooltip"))
        detail_btn.clicked.connect(
            lambda checked=False, k=key, lk=label_key: self.show_resistance_details(
                k, tr(lk)
            )
        )
        is_resistance = key in {"R1", "R2"}
        detail_btn.setVisible(is_resistance)
        detail_btn.setEnabled(False)

        grid_layout.addWidget(label, row, 0)
        grid_layout.addWidget(value_label, row, 1)
        grid_layout.addWidget(unit_label, row, 2)
        grid_layout.addWidget(source_label, row, 3)
        grid_layout.addWidget(warning_btn, row, 4)
        grid_layout.addWidget(info_btn, row, 5)
        grid_layout.addWidget(detail_btn, row, 6)

        self.result_labels[key] = value_label
        self.result_warning_buttons[key] = warning_btn
        self.result_info_buttons[key] = info_btn
        self.result_source_labels[key] = source_label
        if is_resistance:
            self.result_detail_buttons[key] = detail_btn

    def show_result_warning(self, key: str, label_text: str):
        """显示当前结果、当前线圈场景对应的误差与可信度说明。"""
        warning_text = self.result_warning_texts.get(key, "")
        if not warning_text:
            return

        msg = QMessageBox(self)
        msg.setWindowTitle(f"{tr('result_warning_title')} - {label_text}")
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setTextFormat(Qt.TextFormat.PlainText)
        msg.setText(warning_text)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    def show_resistance_details(self, key: str, label_text: str):
        """显示当前计算快照；所有物理分项均直接来自 core 结果对象。"""
        details_key = "tx_resistance_details" if key == "R1" else "rx_resistance_details"
        details = self.last_results.get(details_key, {})
        if not details:
            return
        from core.language import Language

        zh = Language.current == "zh"
        used_value = details.get("used_value_ohm")
        measured_value = details.get("measured_value_ohm")
        estimated_value = details.get("estimated_r_ac_ohm")
        measured = details.get("used_source") == "measured"
        source_text = tr("source_measured") if measured else tr("source_model").format(
            level=details.get("validation_level", "C")
        )

        def ohm(value):
            return "--" if value is None else f"{float(value):.9g} Ω"

        if zh:
            lines = [
                f"{label_text} · {tr('resistance_details_title')}",
                "",
                "一、本次计算采用值",
                f"采用电阻：{ohm(used_value)}",
                f"数据来源：{source_text}",
                "用途：计算当前 Q、理论最大线圈链路效率和最佳效率负载",
                "",
                "二、模型估算过程",
                f"计入模型的导体总长：{details.get('total_length_m', 0.0):.9g} m",
                f"导体温度：{details.get('conductor_temperature_k', 273.15) - 273.15:.6g} ℃",
                f"当前温度 Rdc：{ohm(details.get('estimated_r_dc_ohm'))}",
                f"趋肤后 Rskin：{ohm(details.get('estimated_r_skin_ohm'))}",
                f"额外邻近损耗 Rprox：{ohm(details.get('estimated_r_proximity_ohm'))}",
                f"最终模型 Rac：{ohm(estimated_value)}",
                f"趋肤因子 Kskin：{details.get('skin_factor', 1.0):.6g}",
                f"总邻近因子 Kprox=Rac/Rskin：{details.get('proximity_factor', 1.0):.6g}",
                f"模型编号：{details.get('estimated_model', '--')}",
                f"可信等级：{details.get('estimated_validation_level', 'C')}",
                "关系：Rskin = Rdc × Kskin；Rac = Rskin + Rprox",
            ]
        else:
            lines = [
                f"{label_text} · {tr('resistance_details_title')}",
                "",
                "1. Value used by this calculation",
                f"Resistance used: {ohm(used_value)}",
                f"Source: {source_text}",
                "Used for: Q, theoretical maximum coil-link efficiency and maximum-efficiency load",
                "",
                "2. Model estimate",
                f"Total conductor length in the model: {details.get('total_length_m', 0.0):.9g} m",
                f"Conductor temperature: {details.get('conductor_temperature_k', 273.15) - 273.15:.6g} °C",
                f"Rdc at conductor temperature: {ohm(details.get('estimated_r_dc_ohm'))}",
                f"Rskin: {ohm(details.get('estimated_r_skin_ohm'))}",
                f"Additional Rprox: {ohm(details.get('estimated_r_proximity_ohm'))}",
                f"Final model Rac: {ohm(estimated_value)}",
                f"Skin factor Kskin: {details.get('skin_factor', 1.0):.6g}",
                f"Proximity factor Kprox=Rac/Rskin: {details.get('proximity_factor', 1.0):.6g}",
                f"Model ID: {details.get('estimated_model', '--')}",
                f"Validation level: {details.get('estimated_validation_level', 'C')}",
                "Relation: Rskin = Rdc × Kskin; Rac = Rskin + Rprox",
            ]

        assumptions = details.get("assumptions") or ()
        warning = details.get("model_warning")
        if assumptions:
            lines.extend([
                "",
                "模型假设：" if zh else "Model assumptions:",
                *[f"• {item}" for item in assumptions],
            ])
        if warning:
            lines.extend(["", ("模型限制：" if zh else "Model limitation: ") + str(warning)])

        if measured_value is not None:
            frequency_hz = details.get("measurement_frequency_hz")
            temperature_k = details.get("measurement_temperature_k")
            delta = (
                float(estimated_value) - float(measured_value)
                if estimated_value is not None else None
            )
            relative = (
                delta / float(measured_value) * 100
                if delta is not None and float(measured_value) != 0 else None
            )
            lines.extend([
                "",
                "三、实测对比" if zh else "3. Measurement comparison",
                f"实测串联电阻：{ohm(measured_value)}" if zh else f"Measured series resistance: {ohm(measured_value)}",
                (
                    f"测量频率：{frequency_hz / 1e6:.9g} MHz"
                    if zh and frequency_hz is not None else
                    f"Measurement frequency: {frequency_hz / 1e6:.9g} MHz"
                    if frequency_hz is not None else
                    ("测量频率：--" if zh else "Measurement frequency: --")
                ),
                (
                    f"测量温度：{temperature_k - 273.15:.6g} ℃"
                    if zh and temperature_k is not None else
                    f"Measurement temperature: {temperature_k - 273.15:.6g} °C"
                    if temperature_k is not None else
                    ("测量温度：--" if zh else "Measurement temperature: --")
                ),
                (f"模型－实测：{delta:+.9g} Ω" if zh else f"Model - measured: {delta:+.9g} Ω")
                if delta is not None else "--",
                (
                    f"模型相对实测偏差：{relative:+.3f}%"
                    if zh else f"Model error relative to measurement: {relative:+.3f}%"
                ) if relative is not None else "--",
            ])
        else:
            lines.extend([
                "",
                "三、实测对比：未填写实测交流电阻。"
                if zh else "3. Measurement comparison: no measured AC resistance entered.",
            ])

        dialog = ResistanceDetailsDialog(
            f"{tr('resistance_details_title')} - {label_text}",
            "\n".join(lines),
            self,
        )
        dialog.exec()

    def show_result_info(self, key: str, label_text: str):
        """显示结果参数的计算公式信息。"""
        from PyQt6.QtWidgets import QMessageBox
        from core.calculator import CoilCalculator

        # 详细的公式说明
        info_map = {
            'L1': {
                'name': 'TX电感 (Inductance)',
                'source': '公式来源：V0.11 圆导体平面线圈-连续阿基米德 Neumann-GMR 数值模型；PCB/旧项目-Mohan 1999；螺线管-Lorenz/Nagaoka',
                'formula': '''螺旋线圈（Planar Spiral）:
圆线、铜管、利兹线束的新四参数几何：
沿真实连续阿基米德中心线执行 Neumann 双重数值积分；
重合路径按圆导体外半径 GMR 正则化，并用逐级细化验证收敛。

PCB 与旧内外径项目：
继续使用 Mohan 圆形电流片模型，并明确显示模型 ID；
不会在数值模型失败时静默切换。

螺线管（Solenoid）:
Lorenz/Nagaoka有限长电流片模型:
L = μ₀N²A/l_cs × K_N
其中: A = πr²，l_cs = N × 轴向中心节距
      K_N由完全椭圆积分计算，满足0 < K_N ≤ 1

以上都是空气芯准静态几何自感模型；尚未计入磁芯、金属屏蔽、引线回路和寄生电容。
如输入实测自谐振频率，软件会按工作频率与 SRF 的比例限制 Q 和链路结果。''',
                'description': '''线圈的电感值，表示线圈储存磁场能量的能力。
单位: μH (微亨)
影响因素: 匝数、尺寸、线圈形式
电感越大，储能能力越强，但体积也越大'''
            },
            'R1': {
                'name': 'TX交流电阻 (AC Resistance)',
                'source': '公式来源：V0.10 沿用统一 AC 电阻管线——圆线采用圆柱 Bessel/Kelvin 解与逐匝磁场邻近损耗；PCB 采用矩形趋肤面积与等铜面积圆柱邻近近似',
                'formula': '''统一分项:
R_AC = R_skin + R_proximity
R_DC = ρ(T) × l_total / A_cu

实心圆线:
R_skin/R_DC 由圆柱导体 Bessel/Kelvin 复阻抗求得；
R_proximity 根据其余各匝在本匝处产生的横向 H 场逐匝累加。

PCB:
R_skin 使用矩形截面周边趋肤层的有效面积；
R_proximity 暂用等铜面积圆柱 + 实际逐匝 H 场近似。

铜管/利兹线:
当前只给出趋肤损耗下界，黄色警告会说明尚未计入的邻近损耗。''',
                'description': '''线圈在工作频率下的等效串联电阻（ESR）。
单位: Ω (欧姆)
主要损耗来源:
1. 导体电阻（铜损）
2. 趋肤效应（高频时电流集中在表面）
3. 邻近效应（相邻导体间的影响）
交流电阻越小，线圈损耗越小，效率越高'''
            },
            'Q1': {
                'name': 'TX品质因数 (Quality Factor)',
                'source': '公式来源：Q=ωL/R（标准定义）',
                'formula': '''Q = ωL / R = 2πfL / R

其中:
ω = 2πf （角频率，rad/s）
f = 进入计算内核后的工作频率 (Hz)
L = 电感值 (H)
R = 交流电阻 (Ω)

典型值:
Q < 10: 低Q值
Q = 10-100: 中等Q值
Q > 100: 高Q值''',
                'description': '''品质因数，衡量线圈储能与损耗的比值。
无单位
物理意义: Q = 2π × (储存能量 / 每周期损耗能量)

Q值越高表示:
- 线圈损耗越小
- 传输效率越高
- 带宽越窄（选择性越强）

影响因素:
- 频率越高，Q值越大（如果R不变）
- 交流电阻越小，Q值越大
- 电感越大，Q值越大'''
            },
            'L2': {
                'name': 'RX电感 (Inductance)',
                'source': '公式来源：V0.11 圆导体平面线圈-连续阿基米德 Neumann-GMR 数值模型；PCB/旧项目-Mohan 1999；螺线管-Lorenz/Nagaoka',
                'formula': '''（同TX电感计算公式）

新四参数圆导体螺旋线圈: 连续阿基米德 Neumann-GMR 数值模型
PCB/旧项目: Mohan 圆形电流片模型
螺线管: Lorenz/Nagaoka有限长电流片模型''',
                'description': '''接收线圈的电感值。
单位: μH (微亨)

在WPT系统中:
- TX和RX电感通常设计为相同或接近
- 谐振频率: f = 1 / (2π√(LC))
- 电感匹配有助于提高传输效率'''
            },
            'R2': {
                'name': 'RX交流电阻 (AC Resistance)',
                'source': '公式来源：V0.10 沿用统一 AC 电阻管线（core/material_model.py），规则同 TX 交流电阻',
                'formula': '''（同 TX 交流电阻计算公式）

考虑因素相同:
- 导体电阻
- 趋肤效应
- 邻近效应''',
                'description': '''接收线圈的等效串联电阻。
单位: Ω (欧姆)

RX 交流电阻影响:
- 接收端效率
- 整体系统效率
- 热损耗

通常 RX 交流电阻应尽可能小'''
            },
            'Q2': {
                'name': 'RX品质因数 (Quality Factor)',
                'source': '公式来源：Q=ωL/R（标准定义）',
                'formula': '''Q₂ = ωL₂ / R₂ = 2πfL₂ / R₂

（同TX品质因数计算公式）''',
                'description': '''接收线圈的品质因数。
无单位

系统效率与Q₁Q₂乘积相关:
- Q₁Q₂越大，最大效率越高
- 但Q值过高会降低系统鲁棒性

平衡点: Q₁ × Q₂ = 5 ~ 100（典型值）'''
            },
            'M': {
                'name': '互感 (Mutual Inductance)',
                'source': '公式来源：V0.11 连续阿基米德中心线 Neumann 双重积分；旧项目/螺线管保留 Grover/Maxwell 圆环模型',
                'formula': '''新四参数平面线圈:
M = μ₀/(4π) ∬ (dl₁·dl₂)/R
沿 TX/RX 两条真实连续阿基米德中心线进行复合四点 Gauss-Legendre 数值积分，
通过积分步长减半检查收敛。

旧内外径项目或螺线管:
M_total = s₁s₂ ΣᵢΣⱼ Mᵢⱼ
Mᵢⱼ 使用同轴圆环 Grover/Maxwell 完全椭圆积分。

绕向符号 s₁s₂ 只改变 M 的正负，不改变 |M|。

感应电压:
V₂ = -M × (dI₁/dt)
  = jωMI₁  (正弦稳态)''',
                'description': '''两线圈间的互感，表示耦合强度。
单位: μH (微亨)

物理意义:
- M表示TX线圈电流变化在RX线圈中感应的电压
- M越大，耦合越强，传输功率越大

影响因素:
- 线圈间距（距离越近，M越大）
- 线圈尺寸（尺寸越大，M越大）
- 对准程度（对齐时M最大）
- 两线圈的电感值'''
            },
            'k': {
                'name': '耦合系数 (Coupling Coefficient)',
                'source': '互感 M 先由 TX/RX 当前实际几何计算，再与两个自感反算 k',
                'formula': '''k = M / √(L₁ × L₂)

理论范围: -1 ≤ k ≤ 1
符号由 TX/RX 绕向决定，|k| 表示耦合强度。

分类:
k < 0.1: 松耦合（Loose coupling）
0.1 ≤ k < 0.3: 中等耦合
k ≥ 0.3: 强耦合（Tight coupling）''',
                'description': '''耦合系数，表示磁通链接的紧密程度。
无单位，范围 0-1

k = 0: 完全不耦合（无磁通链接）
k = 1: 完美耦合（所有磁通都链接）

实际WPT系统:
- 近场: k = 0.3 ~ 0.7
- 中距离: k = 0.1 ~ 0.3
- 远场: k < 0.1

k越大:
- 传输功率越大
- 传输距离越短
- 效率潜力越高'''
            },
            'eta_max': {
                'name': '理论最大线圈链路效率',
                'source': '适用于两线圈、SS 串联—串联补偿、同一频率理想谐振、正弦稳态',
                'formula': '''χ = ω²M² / (R₁R₂) = k²Q₁Q₂
η_link,max = χ / (1 + √(1 + χ))²''',
                'description': '''最佳效率负载下，线圈到线圈的理论最大效率。
单位: % (百分比)

注意:
- 不是整机 DC-DC 效率
- 不包括逆变器、整流器、DC/DC 和补偿电容 ESR
- 尚未建立寄生电容预测和强耦合频率分裂模型
- 如输入实测 SRF，V0.10 会执行 20%/50% 集总模型门控
- 仅在最佳效率负载下才可达到该理论上限

提高效率的方法:
1. 增加Q值（降低交流电阻）
2. 优化耦合系数（合适的距离）
3. 使用谐振补偿
4. 阻抗匹配

典型值:
- 近场WPT: 80% ~ 95%
- 中距离WPT: 50% ~ 80%
- 远场WPT: < 50%'''
            },
            'R_opt': {
                'name': '最佳效率负载 (Maximum-Efficiency Load)',
                'source': '适用条件与理论最大线圈链路效率相同',
                'formula': '''χ = ω²M² / (R₁R₂)
R_load,opt = R₂√(1 + χ)''',
                'description': '''理想 SS 谐振线圈链路达到最大效率时的 RX 串联纯电阻负载。
单位: Ω (欧姆)

物理意义:
- 当负载等于 R_load,opt 时，理想线圈链路效率最高
- 偏离R_opt会导致效率下降
- 它不是最大输出功率负载，也不是整流后的 DC 负载

实际应用:
- DC-DC变换器设计参考值
- 负载阻抗匹配目标
- 系统优化依据

负载影响:
R_load < R_opt: 欠阻尼，效率下降
R_load = R_opt: 临界阻尼，效率最高
R_load > R_opt: 过阻尼，效率下降'''
            }
        }

        info = info_map.get(key, {
            'name': label_text,
            'formula': '暂无公式',
            'description': '计算结果'
        })

        msg = QMessageBox(self)
        msg.setWindowTitle(f"计算公式 - {info['name']}")
        msg.setIcon(QMessageBox.Icon.Information)

        text = f"<h3>{info['name']}</h3>"
        if info.get('source'):
            text += f"<p style='color:#8ab4f8;'><b>{info['source']}</b></p>"
        text += f"<p><b>说明：</b>{info['description']}</p>"
        if info['formula']:
            text += f"<p><b>计算公式：</b></p><pre>{info['formula']}</pre>"

        msg.setText(text)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    def get_sanity_warning(self, key: str, results: dict | None = None) -> str:
        """
        基于最近一次计算结果给出合理性提示。

        规则：
        Q>5000 -> 异常偏高提示；Q<20 -> 偏低提示
        k>0.95 -> 接近理论极限提示
        eta_max>99.8% -> 仅为理论上限提示（未计入MOSFET/电容ESR等损耗）
        """
        results = self.last_results if results is None else results
        if not results:
            return ""

        if key in ('Q1', 'Q2'):
            q = results.get(key)
            if q is None:
                return ""
            if q > 5000:
                return tr("sanity_q_too_high")
            if q < 20:
                return tr("sanity_q_low")
            return ""

        if key == 'k':
            k = results.get('k')
            if k is not None and abs(k) > 0.95:
                return tr("sanity_k_limit")
            return ""

        if key == 'eta_max':
            eta = results.get('eta_max')
            if eta is not None and eta > 0.998:
                return tr("sanity_efficiency_limit")
            return ""

        return ""

    def on_auto_update_changed(self, checked: bool):
        """处理自动更新状态改变。"""
        self.auto_calc_enabled = checked
        print(f"Auto update: {'enabled' if self.auto_calc_enabled else 'disabled'}")

        # 根据自动更新状态控制计算按钮
        self.calculate_btn.setEnabled(not checked)  # 自动更新开启时禁用计算按钮

        # 如果开启自动更新，立即触发一次计算
        if self.auto_calc_enabled:
            self.params_changed.emit()

    def on_param_input_changed(self):
        """处理系统参数输入改变。"""
        self.validate_inputs(show_dialog=False)
        # 始终通知主窗口清除过期结果；是否自动重算由主窗口决定。
        self.params_changed.emit()

    def on_freq_shortcut_selected(self, text: str):
        """处理快捷频率选择。"""
        if text == tr("select_common_freq") or text == "-- 选择常用频率 --":
            return

        # 提取频率数值
        freq_map = {
            "6.78 MHz": "6.78",
            "13.56 MHz": "13.56",
            "27.12 MHz": "27.12",
            "40.68 MHz": "40.68",
            "85 kHz": "0.085",
            "125 kHz": "0.125"
        }

        freq_value = freq_map.get(text, "")
        if freq_value:
            self.freq_input.setText(freq_value)

        # 重置下拉框显示为提示文字
        self.freq_shortcuts_combo.blockSignals(True)
        self.freq_shortcuts_combo.setCurrentIndex(0)
        self.freq_shortcuts_combo.blockSignals(False)

    def get_frequency(self) -> float:
        """
        获取工作频率（MHz）

        返回：
            float: 频率值（MHz）
        """
        try:
            freq_text = self.freq_input.text()
            return float(freq_text) if freq_text else 6.78
        except ValueError:
            return 6.78

    def get_distance(self) -> float:
        """
        获取线圈间距（mm）

        返回：
            float: 间距值（mm）
        """
        try:
            distance_text = self.distance_input.text()
            return float(distance_text) if distance_text else 50.0
        except ValueError:
            return 50.0

    def validate_inputs(self, show_dialog: bool = False) -> ValidationResult:
        """校验频率和轴向间距，并更新红框与警告符号。"""
        result = validate_and_convert_system(
            self.freq_input.text().strip() or None,
            self.distance_input.text().strip() or None,
        )
        self.last_validation = result
        controls = {
            "frequency": (self.freq_input, self.freq_warning_label),
            "distance": (self.distance_input, self.distance_warning_label),
        }
        for widget, warning in controls.values():
            widget.setStyleSheet("")
            widget.setToolTip("")
            warning.hide()

        if result.valid:
            self.validation_label.hide()
            self.validation_label.clear()
            self._last_dialog_signature = None
            return result

        from core.language import Language
        language = Language.current
        messages = []
        for issue in result.issues:
            message = issue.message(language)
            messages.append(message)
            for field in issue.fields:
                if field not in controls:
                    continue
                widget, warning = controls[field]
                widget.setStyleSheet(
                    "border: 2px solid #ff4d4f; background-color: #4a1f1f; color: white;"
                )
                widget.setToolTip(message)
                warning.setToolTip(message)
                warning.show()
        self.validation_label.setText(
            f"⚠ {tr('validation_issues')}\n• " + "\n• ".join(messages)
        )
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
        result = self.validate_inputs(show_dialog=show_dialog)
        return result.si_params if result.valid else None

    def update_results(self, results: dict):
        """
        更新计算结果显示

        参数：
            results: 计算结果字典
        """
        self.last_results = results if isinstance(results, dict) else {}
        # 格式化并更新各个结果标签
        for key, value_label in self.result_labels.items():
            if key in results:
                value = results[key]
                if value is not None:
                    # 调试：打印值类型
                    if isinstance(value, (list, tuple)):
                        print(f"Warning: {key} is a tuple/list: {value}")
                        value = value[0] if len(value) > 0 else 0  # 取第一个值

                    # 根据不同类型格式化数值
                    if key in ['L1', 'L2', 'M']:
                        text = f"{value * 1e6:.4f}"
                    elif key in ['R1', 'R2', 'R_opt']:
                        text = f"{value:.6f}"
                    elif key in ['Q1', 'Q2']:
                        text = f"{value:.2f}"
                    elif key == 'k':
                        text = f"{value:.6f}"
                    elif key == 'eta_max':
                        # 将0-1的小数转换为百分比显示
                        text = f"{value * 100:.2f}"
                    else:
                        text = f"{value:.4f}"
                else:
                    text = "--"
            else:
                text = "--"

            value_label.setText(text)

        for key, source_label in self.result_source_labels.items():
            details_key = (
                "tx_resistance_details" if key == "R1"
                else "rx_resistance_details" if key == "R2"
                else None
            )
            details = results.get(details_key, {}) if details_key else {}
            detail_button = self.result_detail_buttons.get(key)
            if not details:
                source_label.clear()
                source_label.hide()
                if detail_button is not None:
                    detail_button.setEnabled(False)
                continue
            if details.get("used_source") == "measured":
                text = tr("source_measured")
            elif "LOWER_BOUND" in str(details.get("estimated_model", "")):
                text = tr("source_lower_bound")
            else:
                text = tr("source_model").format(
                    level=details.get("validation_level", "C")
                )
            source_label.setText(text)
            source_label.show()
            if detail_button is not None:
                detail_button.setEnabled(True)

        warning_map = results.get("result_warnings", {})
        if not isinstance(warning_map, dict):
            warning_map = {}
        for key, warning_btn in self.result_warning_buttons.items():
            raw_warning = warning_map.get(key, [])
            if isinstance(raw_warning, str):
                warning_items = [raw_warning]
            elif isinstance(raw_warning, (list, tuple)):
                warning_items = [str(item) for item in raw_warning if item]
            else:
                warning_items = []

            sanity_warning = self.get_sanity_warning(key, results)
            if sanity_warning:
                warning_items.append(f"{tr('sanity_warning_prefix')}: {sanity_warning}")

            warning_items = list(
                dict.fromkeys(item.strip() for item in warning_items if item.strip())
            )
            has_result_slot = key in results
            if has_result_slot and warning_items:
                warning_text = "\n\n".join(warning_items)
                self.result_warning_texts[key] = warning_text
                warning_btn.setToolTip(
                    f"{tr('result_warning_tooltip')}\n\n{warning_text}"
                )
                warning_btn.show()
            else:
                self.result_warning_texts.pop(key, None)
                warning_btn.setToolTip(tr("result_warning_tooltip"))
                warning_btn.hide()

    def retranslate_ui(self):
        """在语言切换时重新翻译 UI 文本。"""
        # 更新标题
        self.title_label.setText(f"<h2>{tr('system_params')}</h2>")

        # 更新GroupBox标题
        self.freq_group.setTitle(tr("working_frequency"))
        self.distance_group.setTitle(tr("coil_distance"))
        self.tx_results_group.setTitle(tr("tx_results"))
        self.rx_results_group.setTitle(tr("rx_results"))
        self.system_results_group.setTitle(tr("system_results"))

        # 更新标签文本
        self.freq_input.setPlaceholderText(tr("freq_placeholder"))
        self.freq_unit_label.setText(tr("unit_mhz"))
        self.freq_shortcuts_label.setText(tr("common_freq"))
        self.distance_label.setText(tr("distance") + ":")
        self.distance_unit_label.setText(tr("unit_mm"))
        self.auto_label.setText(tr("auto_update"))
        self.calculate_btn.setText(tr("btn_calculate"))

        # 更新结果参数名称标签
        for key, label_info in self.result_name_labels.items():
            label_info['label'].setText(f"{tr(label_info['key'])}:")

        for info_btn in self.result_info_buttons.values():
            info_btn.setToolTip(tr("result_info_tooltip"))
            info_btn.setAccessibleName(tr("result_info_tooltip"))
        for key, warning_btn in self.result_warning_buttons.items():
            warning_text = self.result_warning_texts.get(key, "")
            tooltip = tr("result_warning_tooltip")
            if warning_text:
                tooltip += f"\n\n{warning_text}"
            warning_btn.setToolTip(tooltip)
            warning_btn.setAccessibleName(tr("result_warning_tooltip"))
        for detail_btn in self.result_detail_buttons.values():
            detail_btn.setText(tr("result_details"))
            detail_btn.setToolTip(tr("result_details_tooltip"))
            detail_btn.setAccessibleName(tr("result_details_tooltip"))

        # 更新快捷频率下拉框
        self.freq_shortcuts_combo.blockSignals(True)
        current_idx = self.freq_shortcuts_combo.currentIndex()
        self.freq_shortcuts_combo.clear()
        self.freq_shortcuts_combo.addItems([
            tr("select_common_freq"),
            "6.78 MHz",
            "13.56 MHz",
            "27.12 MHz",
            "40.68 MHz",
            "85 kHz",
            "125 kHz"
        ])
        self.freq_shortcuts_combo.setCurrentIndex(current_idx)
        self.freq_shortcuts_combo.blockSignals(False)
