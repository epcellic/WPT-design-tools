"""
线圈参数面板（TX或RX）
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
                             QLabel, QLineEdit, QComboBox, QPushButton,
                             QGroupBox, QScrollArea, QMessageBox)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QDoubleValidator, QIntValidator


class CoilPanel(QWidget):
    """线圈参数面板"""

    params_changed = pyqtSignal()

    def __init__(self, title: str, coil_id: str = "TX"):
        super().__init__()
        self.title = title
        self.coil_id = coil_id
        self.input_widgets = {}
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # 标题
        title_label = QLabel(f"<h2>{self.title}</h2>")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        # 线圈形式选择
        form_group = QGroupBox("线圈形式")
        form_layout = QVBoxLayout(form_group)

        self.coil_type_combo = QComboBox()
        self.coil_type_combo.addItems(["螺旋线", "螺线管"])
        self.coil_type_combo.currentTextChanged.connect(self.on_coil_type_changed)
        form_layout.addWidget(self.coil_type_combo)

        scroll_layout.addWidget(form_group)

        # 线圈材料选择
        material_group = QGroupBox("线圈材料")
        material_layout = QVBoxLayout(material_group)

        self.material_combo = QComboBox()
        self.material_combo.addItems(["PCB", "铜线", "铜管", "利兹线"])
        self.material_combo.currentTextChanged.connect(self.on_material_changed)
        material_layout.addWidget(self.material_combo)

        scroll_layout.addWidget(material_group)

        # 参数输入区域
        self.params_group = QGroupBox("输入参数")
        self.params_layout = QFormLayout(self.params_group)
        self.params_layout.setSpacing(8)

        scroll_layout.addWidget(self.params_group)

        # 置信内阻（通用）
        override_group = QGroupBox("置信内阻（可选）")
        override_layout = QFormLayout(override_group)

        self.r_override_input = self.create_input_with_info(
            "R_override", "置信内阻", "Ω"
        )
        override_layout.addRow(self.r_override_input['row_label'],
                              self.r_override_input['row_widget'])

        scroll_layout.addWidget(override_group)

        scroll_layout.addStretch()

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

        # 初始化参数输入
        self.update_parameter_inputs()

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
        input_widget.setPlaceholderText(f"输入{label}")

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
        unit_label.setFixedWidth(40)

        # 信息按钮
        info_btn = QPushButton("ℹ")
        info_btn.setFixedSize(24, 24)
        info_btn.setToolTip("点击查看参数说明")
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

        # 根据组合添加相应的输入框
        if coil_type == "螺旋线":
            # 通用参数
            inputs = [
                ('d_out', '外径', 'mm', 'double', '100'),
                ('d_in', '内径', 'mm', 'double', '50'),
                ('n', '匝数', '匝', 'int', '10'),
            ]

            if material == "PCB":
                inputs.extend([
                    ('width', '线宽', 'mm', 'double', '2'),
                    ('spacing', '线间距', 'mm', 'double', '2'),
                    ('thickness', '铜厚', 'mm', 'double', '0.035'),
                ])
            elif material == "利兹线":
                inputs.extend([
                    ('n_strands', '股数', '股', 'int', '100'),
                    ('d_strand', '单股直径', 'mm', 'double', '0.1'),
                ])
            else:  # 铜线、铜管
                inputs.append(('wire_diameter', '导线直径', 'mm', 'double', '1.0'))

        else:  # 螺线管
            inputs = [
                ('diameter', '线圈直径', 'mm', 'double', '50'),
                ('length', '线圈长度', 'mm', 'double', '100'),
                ('n', '匝数', '匝', 'int', '20'),
            ]

            if material == "PCB":
                # 螺线管很少用PCB，但仍提供选项
                inputs.append(('thickness', '铜厚', 'mm', 'double', '0.035'))
            elif material == "利兹线":
                inputs.extend([
                    ('n_strands', '股数', '股', 'int', '100'),
                    ('d_strand', '单股直径', 'mm', 'double', '0.1'),
                ])
            else:
                inputs.append(('wire_diameter', '导线直径', 'mm', 'double', '1.0'))

        # 创建并添加输入框
        for param_key, label, unit, val_type, default_val in inputs:
            widget_dict = self.create_input_with_info(param_key, label, unit, val_type)
            widget_dict['input'].setText(default_val)

            self.params_layout.addRow(widget_dict['row_label'],
                                     widget_dict['row_widget'])
            self.input_widgets[param_key] = widget_dict

    def on_coil_type_changed(self):
        """线圈类型改变"""
        self.update_parameter_inputs()
        self.params_changed.emit()

    def on_material_changed(self):
        """材料改变"""
        self.update_parameter_inputs()
        self.params_changed.emit()

    def on_param_changed(self):
        """参数改变"""
        self.params_changed.emit()

    def show_parameter_info(self, param_key: str):
        """显示参数信息对话框"""
        from core.calculator import CoilCalculator

        info = CoilCalculator.get_parameter_info(param_key)

        msg = QMessageBox(self)
        msg.setWindowTitle(f"参数说明 - {info['name']}")
        msg.setIcon(QMessageBox.Icon.Information)

        text = f"<h3>{info['name']}</h3>"
        if info['unit']:
            text += f"<p><b>单位：</b>{info['unit']}</p>"
        text += f"<p><b>说明：</b>{info['description']}</p>"
        if info['formula']:
            text += f"<p><b>计算公式：</b></p><pre>{info['formula']}</pre>"

        msg.setText(text)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    def get_parameters(self) -> dict:
        """获取当前所有参数"""
        params = {
            'coil_type': 'spiral' if self.coil_type_combo.currentText() == "螺旋线" else 'solenoid',
            'material': self.material_combo.currentText(),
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
