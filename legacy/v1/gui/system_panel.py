"""
系统参数与计算结果面板
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QComboBox, QGroupBox,
                             QGridLayout, QPushButton, QScrollArea)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDoubleValidator, QFont


class SystemPanel(QWidget):
    """系统参数与计算结果面板"""

    params_changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.result_labels = {}
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # 标题
        title_label = QLabel("<h2>系统参数与计算结果</h2>")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        # 频率选择
        freq_group = QGroupBox("工作频率")
        freq_layout = QFormLayout(freq_group)

        self.freq_combo = QComboBox()
        self.freq_combo.addItems(["6.78 MHz", "13.56 MHz", "自定义"])
        self.freq_combo.currentTextChanged.connect(self.on_freq_type_changed)
        freq_layout.addRow("频率选择:", self.freq_combo)

        self.custom_freq_input = QLineEdit()
        self.custom_freq_input.setPlaceholderText("输入频率")
        validator = QDoubleValidator(0.001, 999.0, 3)
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.custom_freq_input.setValidator(validator)
        self.custom_freq_input.setEnabled(False)
        self.custom_freq_input.textChanged.connect(self.params_changed.emit)

        custom_widget = QWidget()
        custom_layout = QHBoxLayout(custom_widget)
        custom_layout.setContentsMargins(0, 0, 0, 0)
        custom_layout.addWidget(self.custom_freq_input)
        custom_layout.addWidget(QLabel("MHz"))

        freq_layout.addRow("自定义频率:", custom_widget)

        scroll_layout.addWidget(freq_group)

        # 线圈间距
        distance_group = QGroupBox("线圈间距")
        distance_layout = QFormLayout(distance_group)

        self.distance_input = QLineEdit("50")
        distance_validator = QDoubleValidator(0.1, 999999.0, 2)
        distance_validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.distance_input.setValidator(distance_validator)
        self.distance_input.textChanged.connect(self.params_changed.emit)

        distance_widget = QWidget()
        distance_hlayout = QHBoxLayout(distance_widget)
        distance_hlayout.setContentsMargins(0, 0, 0, 0)
        distance_hlayout.addWidget(self.distance_input)
        distance_hlayout.addWidget(QLabel("mm"))

        distance_layout.addRow("间距:", distance_widget)

        scroll_layout.addWidget(distance_group)

        # 计算按钮
        calculate_btn = QPushButton("🔄 计算")
        calculate_btn.setMinimumHeight(35)
        calculate_btn.setStyleSheet("""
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
        """)
        calculate_btn.clicked.connect(self.params_changed.emit)
        scroll_layout.addWidget(calculate_btn)

        scroll_layout.addSpacing(10)

        # 计算结果 - TX
        tx_results_group = QGroupBox("TX线圈计算结果")
        tx_results_layout = QGridLayout(tx_results_group)
        tx_results_layout.setSpacing(8)

        self.add_result_row(tx_results_layout, 0, "TX电感 (L₁)", "L1", "μH")
        self.add_result_row(tx_results_layout, 1, "TX内阻 (R₁)", "R1", "Ω")
        self.add_result_row(tx_results_layout, 2, "TX品质因数 (Q₁)", "Q1", "")

        scroll_layout.addWidget(tx_results_group)

        # 计算结果 - RX
        rx_results_group = QGroupBox("RX线圈计算结果")
        rx_results_layout = QGridLayout(rx_results_group)
        rx_results_layout.setSpacing(8)

        self.add_result_row(rx_results_layout, 0, "RX电感 (L₂)", "L2", "μH")
        self.add_result_row(rx_results_layout, 1, "RX内阻 (R₂)", "R2", "Ω")
        self.add_result_row(rx_results_layout, 2, "RX品质因数 (Q₂)", "Q2", "")

        scroll_layout.addWidget(rx_results_group)

        # 计算结果 - 系统
        system_results_group = QGroupBox("系统参数计算结果")
        system_results_layout = QGridLayout(system_results_group)
        system_results_layout.setSpacing(8)

        self.add_result_row(system_results_layout, 0, "互感 (M)", "M", "μH")
        self.add_result_row(system_results_layout, 1, "耦合系数 (k)", "k", "")
        self.add_result_row(system_results_layout, 2, "最大效率 (η_max)", "eta_max", "%")
        self.add_result_row(system_results_layout, 3, "最优负载 (R_opt)", "R_opt", "Ω")

        scroll_layout.addWidget(system_results_group)

        scroll_layout.addStretch()

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

    def add_result_row(self, grid_layout: QGridLayout, row: int,
                       label_text: str, key: str, unit: str):
        """
        添加结果显示行

        参数：
            grid_layout: 网格布局
            row: 行索引
            label_text: 标签文字
            key: 结果键名
            unit: 单位
        """
        label = QLabel(f"{label_text}:")
        label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        value_label = QLabel("--")
        value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        value_label.setStyleSheet("""
            QLabel {
                background-color: #f0f0f0;
                padding: 5px;
                border: 1px solid #ccc;
                border-radius: 3px;
                min-width: 100px;
            }
        """)

        # 设置等宽字体以便对齐
        font = QFont("Consolas, Courier New, monospace")
        value_label.setFont(font)

        unit_label = QLabel(unit)
        unit_label.setMinimumWidth(40)

        grid_layout.addWidget(label, row, 0)
        grid_layout.addWidget(value_label, row, 1)
        grid_layout.addWidget(unit_label, row, 2)

        self.result_labels[key] = value_label

    def on_freq_type_changed(self):
        """频率类型改变"""
        freq_type = self.freq_combo.currentText()
        if freq_type == "自定义":
            self.custom_freq_input.setEnabled(True)
            self.custom_freq_input.setFocus()
        else:
            self.custom_freq_input.setEnabled(False)
            self.custom_freq_input.clear()

        # 触发参数改变信号
        self.params_changed.emit()

    def get_frequency(self) -> float:
        """
        获取当前频率（单位：Hz）

        返回：
            频率（Hz）
        """
        freq_type = self.freq_combo.currentText()

        if freq_type == "6.78 MHz":
            return 6.78e6
        elif freq_type == "13.56 MHz":
            return 13.56e6
        else:  # 自定义
            try:
                freq_mhz = float(self.custom_freq_input.text())
                return freq_mhz * 1e6
            except (ValueError, AttributeError):
                return 6.78e6  # 默认值

    def get_distance(self) -> float:
        """
        获取线圈间距（单位：mm）

        返回：
            间距（mm）
        """
        try:
            return float(self.distance_input.text())
        except (ValueError, AttributeError):
            return 50.0  # 默认值

    def update_results(self, results: dict):
        """
        更新计算结果显示

        参数：
            results: 计算结果字典
        """
        # TX结果
        if 'L1' in results:
            self.result_labels['L1'].setText(f"{results['L1']:.4f}")
        if 'R1' in results:
            self.result_labels['R1'].setText(f"{results['R1']:.4f}")
        if 'Q1' in results:
            self.result_labels['Q1'].setText(f"{results['Q1']:.2f}")

        # RX结果
        if 'L2' in results:
            self.result_labels['L2'].setText(f"{results['L2']:.4f}")
        if 'R2' in results:
            self.result_labels['R2'].setText(f"{results['R2']:.4f}")
        if 'Q2' in results:
            self.result_labels['Q2'].setText(f"{results['Q2']:.2f}")

        # 系统结果
        if 'M' in results:
            self.result_labels['M'].setText(f"{results['M']:.4f}")
        if 'k' in results:
            self.result_labels['k'].setText(f"{results['k']:.4f}")
        if 'eta_max' in results:
            self.result_labels['eta_max'].setText(f"{results['eta_max']:.2f}")
        if 'R_opt' in results:
            self.result_labels['R_opt'].setText(f"{results['R_opt']:.4f}")

    def clear_results(self):
        """清空结果显示"""
        for label in self.result_labels.values():
            label.setText("--")
