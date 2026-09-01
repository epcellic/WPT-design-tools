"""
公式设置弹窗
左侧：5种线圈搭配的切换选项卡
右侧：当前搭配的计算公式下拉栏 + 公式渲染(markdown样式) + 公式介绍
"""
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QVBoxLayout, QListWidget,
                             QListWidgetItem, QComboBox, QLabel, QTextBrowser,
                             QGroupBox, QPushButton, QWidget, QFrame)
from PyQt6.QtCore import Qt, pyqtSignal
from core.inductance_formulas import FormulaRegistry, FormulaSettings, COIL_COMBOS


class FormulaDialog(QDialog):
    """公式设置对话框"""

    # 公式选择发生变化时发射（通知主窗口重新计算）
    formula_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.registry = FormulaRegistry()
        self.current_combo_key = COIL_COMBOS[0][0]
        self._changed = False
        self.init_ui()
        # 默认选中第一个搭配
        self.combo_list.setCurrentRow(0)

    def init_ui(self):
        self.setWindowTitle("计算公式设置")
        self.setMinimumSize(760, 520)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        # ===== 左侧：线圈搭配选项卡 =====
        left_group = QGroupBox("线圈搭配")
        left_layout = QVBoxLayout(left_group)

        self.combo_list = QListWidget()
        self.combo_list.setMaximumWidth(200)
        for combo_key, display_name, _, _ in COIL_COMBOS:
            item = QListWidgetItem(display_name)
            item.setData(Qt.ItemDataRole.UserRole, combo_key)
            self.combo_list.addItem(item)
        self.combo_list.currentRowChanged.connect(self.on_combo_selected)
        left_layout.addWidget(self.combo_list)

        left_group.setMaximumWidth(220)
        main_layout.addWidget(left_group)

        # ===== 右侧：公式选择与展示 =====
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # 当前搭配标题
        self.combo_title = QLabel()
        self.combo_title.setStyleSheet("font-size: 14pt; font-weight: bold; padding: 4px;")
        right_layout.addWidget(self.combo_title)

        # 公式下拉栏
        formula_row = QWidget()
        formula_row_layout = QHBoxLayout(formula_row)
        formula_row_layout.setContentsMargins(0, 0, 0, 0)
        formula_row_layout.addWidget(QLabel("计算公式:"))

        self.formula_combo = QComboBox()
        self.formula_combo.currentIndexChanged.connect(self.on_formula_selected)
        formula_row_layout.addWidget(self.formula_combo, stretch=1)

        right_layout.addWidget(formula_row)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        right_layout.addWidget(line)

        # 公式渲染 + 介绍区域
        self.detail_browser = QTextBrowser()
        self.detail_browser.setOpenExternalLinks(False)
        self.detail_browser.setStyleSheet(
            "QTextBrowser { background-color: #2b2b2b; border: 1px solid #444; "
            "border-radius: 6px; padding: 10px; }"
        )
        right_layout.addWidget(self.detail_browser, stretch=1)

        main_layout.addWidget(right_widget, stretch=1)

    def on_combo_selected(self, row: int):
        """切换线圈搭配"""
        if row < 0:
            return
        item = self.combo_list.item(row)
        self.current_combo_key = item.data(Qt.ItemDataRole.UserRole)

        # 找到当前搭配的显示名和 coil_type/material
        combo_info = next((c for c in COIL_COMBOS if c[0] == self.current_combo_key), None)
        if not combo_info:
            return
        _, display_name, coil_type_zh, material_zh = combo_info
        self.combo_title.setText(display_name)

        # 填充该搭配可用的公式
        applicable = self.registry.get_applicable_formulas(coil_type_zh, material_zh)
        current_selected = FormulaSettings.get_formula(self.current_combo_key)

        self.formula_combo.blockSignals(True)
        self.formula_combo.clear()
        default_key = FormulaSettings._defaults.get(self.current_combo_key)
        for fkey in applicable:
            info = self.registry.get_formula_info(fkey)
            label = f"{info['name']} ({info['accuracy']})"
            if fkey == default_key:
                label += "  ★推荐"
            self.formula_combo.addItem(label, fkey)

        # 选中当前已保存的公式
        idx = self.formula_combo.findData(current_selected)
        if idx >= 0:
            self.formula_combo.setCurrentIndex(idx)
        self.formula_combo.blockSignals(False)

        self.update_detail()

    def on_formula_selected(self):
        """选择公式"""
        fkey = self.formula_combo.currentData()
        if not fkey:
            return
        FormulaSettings.set_formula(self.current_combo_key, fkey)
        self._changed = True
        self.update_detail()
        self.formula_changed.emit()

    def update_detail(self):
        """更新右侧公式渲染与介绍"""
        fkey = self.formula_combo.currentData()
        if not fkey:
            self.detail_browser.clear()
            return

        info = self.registry.get_formula_info(fkey)
        default_key = FormulaSettings._defaults.get(self.current_combo_key)
        is_default = (fkey == default_key)

        badge = ("<span style='color:#4caf50; font-weight:bold;'>"
                 "★ 当前学术界最权威/最准确</span>") if is_default else ""

        html = f"""
        <div style='color:#e0e0e0; font-family:"Segoe UI",sans-serif;'>
            <h2 style='margin-bottom:2px;'>{info['name']}</h2>
            {badge}
            <div style='background-color:#1e1e1e; border-radius:6px;
                        padding:12px; margin:14px 0; color:#82aaff;'>
                {info['html']}
            </div>
            <table style='margin-top:8px;'>
                <tr><td style='color:#999; padding:3px 12px 3px 0;'>精度</td>
                    <td style='color:#fff;'>{info['accuracy']}</td></tr>
                <tr><td style='color:#999; padding:3px 12px 3px 0;'>适用范围</td>
                    <td style='color:#fff;'>{info['range']}</td></tr>
            </table>
            <p style='color:#ccc; margin-top:12px; line-height:1.5;'>
                <b style='color:#999;'>说明：</b>{info['description']}
            </p>
        </div>
        """
        self.detail_browser.setHtml(html)
