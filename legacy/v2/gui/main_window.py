"""
主窗口 - 重构版本，包含菜单栏和新布局
"""
import sys
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QSplitter, QMenuBar, QMenu, QMessageBox)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup
from legacy.v2.gui.coil_panel import CoilPanelV2
from legacy.v1.gui.system_panel import SystemPanel
from core.calculator import CoilCalculator
from core.visualizer import CoilVisualizer
from core.language import tr, Language


class MainWindowV2(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.tx_panel = None
        self.rx_panel = None
        self.system_panel = None
        self.init_ui()
        self.setup_menubar()
        self.connect_signals()

    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"{tr('app_name')} {tr('version')}")
        self.setGeometry(100, 100, 1600, 900)

        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)

        # 水平分割器：TX | RX | System
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # TX线圈面板
        self.tx_panel = CoilPanelV2(tr("tx_coil"), "TX")
        splitter.addWidget(self.tx_panel)

        # RX线圈面板
        self.rx_panel = CoilPanelV2(tr("rx_coil"), "RX")
        splitter.addWidget(self.rx_panel)

        # 系统参数面板
        self.system_panel = SystemPanel()
        splitter.addWidget(self.system_panel)

        # 设置各部分的初始宽度比例
        splitter.setSizes([500, 500, 600])

        main_layout.addWidget(splitter)

    def setup_menubar(self):
        """设置菜单栏"""
        menubar = self.menuBar()

        # === 文件菜单 ===
        file_menu = menubar.addMenu(tr("menu_file"))

        new_action = QAction(tr("file_new"), self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self.on_file_new)
        file_menu.addAction(new_action)

        open_action = QAction(tr("file_open"), self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.on_file_open)
        file_menu.addAction(open_action)

        save_action = QAction(tr("file_save"), self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.on_file_save)
        file_menu.addAction(save_action)

        save_as_action = QAction(tr("file_save_as"), self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.on_file_save_as)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        export_action = QAction(tr("file_export"), self)
        export_action.triggered.connect(self.on_file_export)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QAction(tr("file_exit"), self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # === 视图菜单 ===
        view_menu = menubar.addMenu(tr("menu_view"))

        reset_camera_action = QAction(tr("view_reset_camera"), self)
        reset_camera_action.triggered.connect(self.on_view_reset_camera)
        view_menu.addAction(reset_camera_action)

        view_menu.addSeparator()

        # 相机视角子菜单
        camera_submenu = view_menu.addMenu("Camera Views")

        top_action = QAction(tr("view_top"), self)
        top_action.triggered.connect(lambda: self.set_camera_view('top'))
        camera_submenu.addAction(top_action)

        bottom_action = QAction(tr("view_bottom"), self)
        bottom_action.triggered.connect(lambda: self.set_camera_view('bottom'))
        camera_submenu.addAction(bottom_action)

        front_action = QAction(tr("view_front"), self)
        front_action.triggered.connect(lambda: self.set_camera_view('front'))
        camera_submenu.addAction(front_action)

        back_action = QAction(tr("view_back"), self)
        back_action.triggered.connect(lambda: self.set_camera_view('back'))
        camera_submenu.addAction(back_action)

        left_action = QAction(tr("view_left"), self)
        left_action.triggered.connect(lambda: self.set_camera_view('left'))
        camera_submenu.addAction(left_action)

        right_action = QAction(tr("view_right"), self)
        right_action.triggered.connect(lambda: self.set_camera_view('right'))
        camera_submenu.addAction(right_action)

        isometric_action = QAction(tr("view_isometric"), self)
        isometric_action.triggered.connect(lambda: self.set_camera_view('isometric'))
        camera_submenu.addAction(isometric_action)

        # === 工具菜单 ===
        tools_menu = menubar.addMenu(tr("menu_tools"))

        calculate_action = QAction(tr("tools_calculate"), self)
        calculate_action.setShortcut("F5")
        calculate_action.triggered.connect(self.on_params_changed)
        tools_menu.addAction(calculate_action)

        optimize_action = QAction(tr("tools_optimize"), self)
        optimize_action.triggered.connect(self.on_tools_optimize)
        tools_menu.addAction(optimize_action)

        compare_action = QAction(tr("tools_compare"), self)
        compare_action.triggered.connect(self.on_tools_compare)
        tools_menu.addAction(compare_action)

        # === 设置菜单 ===
        settings_menu = menubar.addMenu(tr("menu_settings"))

        # 语言子菜单
        language_menu = settings_menu.addMenu(tr("settings_language"))

        # 创建语言动作组（单选）
        language_group = QActionGroup(self)
        language_group.setExclusive(True)

        chinese_action = QAction(tr("settings_chinese"), self, checkable=True)
        chinese_action.setChecked(Language.get_current() == "zh")
        chinese_action.triggered.connect(lambda: self.change_language("zh"))
        language_group.addAction(chinese_action)
        language_menu.addAction(chinese_action)

        english_action = QAction(tr("settings_english"), self, checkable=True)
        english_action.setChecked(Language.get_current() == "en")
        english_action.triggered.connect(lambda: self.change_language("en"))
        language_group.addAction(english_action)
        language_menu.addAction(english_action)

        settings_menu.addSeparator()

        preferences_action = QAction(tr("settings_preferences"), self)
        preferences_action.triggered.connect(self.on_settings_preferences)
        settings_menu.addAction(preferences_action)

    def connect_signals(self):
        """连接信号"""
        self.tx_panel.params_changed.connect(self.on_params_changed)
        self.rx_panel.params_changed.connect(self.on_params_changed)
        self.system_panel.params_changed.connect(self.on_params_changed)

    def on_params_changed(self):
        """参数改变时的处理"""
        try:
            # 获取所有参数
            tx_params = self.tx_panel.get_parameters()
            rx_params = self.rx_panel.get_parameters()
            freq = self.system_panel.get_frequency()
            distance = self.system_panel.get_distance()

            system_params = {
                'frequency': freq,
                'distance': distance
            }

            # 计算所有参数
            results = self.calculate_all_parameters(tx_params, rx_params, system_params)

            # 更新结果显示
            self.system_panel.update_results(results)

            # 更新3D视图
            self.update_3d_views(tx_params, rx_params, distance)
        except Exception as e:
            print(f"Error in on_params_changed: {e}")
            import traceback
            traceback.print_exc()

    def calculate_all_parameters(self, tx_params: dict, rx_params: dict,
                                 system_params: dict) -> dict:
        """计算所有参数"""
        freq = system_params['frequency']
        distance = system_params['distance']

        # 计算TX参数
        tx_results = self.calculate_coil_parameters(tx_params, freq, "TX")

        # 计算RX参数
        rx_results = self.calculate_coil_parameters(rx_params, freq, "RX")

        # 计算系统参数
        L1 = tx_results['L']
        L2 = rx_results['L']
        R1 = tx_results['R']
        R2 = rx_results['R']
        Q1 = tx_results['Q']
        Q2 = rx_results['Q']

        # 获取线圈特征尺寸用于耦合系数计算
        if tx_params['coil_type'] == 'spiral':
            d1 = tx_params.get('d_out', 0)
        else:
            d1 = tx_params.get('diameter', 0)

        if rx_params['coil_type'] == 'spiral':
            d2 = rx_params.get('d_out', 0)
        else:
            d2 = rx_params.get('diameter', 0)

        # 耦合系数
        k = CoilCalculator.calculate_coupling_coefficient(
            d1, d2, distance,
            coil_type=tx_params['coil_type']
        )

        # 互感
        M = CoilCalculator.calculate_mutual_inductance(L1, L2, k)

        # 最大效率
        eta_max = CoilCalculator.calculate_maximum_efficiency(Q1, Q2, k)

        # 最优负载
        R_opt = CoilCalculator.calculate_optimal_load(L2, R2, M, Q2, freq)

        # 汇总结果
        results = {
            'L1': L1,
            'R1': R1,
            'Q1': Q1,
            'L2': L2,
            'R2': R2,
            'Q2': Q2,
            'M': M,
            'k': k,
            'eta_max': eta_max,
            'R_opt': R_opt
        }

        return results

    def calculate_coil_parameters(self, params: dict, freq: float, coil_id: str) -> dict:
        """计算单个线圈的参数"""
        coil_type = params['coil_type']
        material = params['material']

        # 计算电感
        if coil_type == 'spiral':
            L = CoilCalculator.calculate_spiral_inductance(
                params.get('d_out', 0),
                params.get('d_in', 0),
                params.get('n', 1),
                params.get('width', 2),
                params.get('spacing', 2)
            )
        else:  # solenoid
            L = CoilCalculator.calculate_solenoid_inductance(
                params.get('diameter', 0),
                params.get('length', 0),
                params.get('n', 1)
            )

        # 计算内阻
        R_override = params.get('R_override')
        if R_override is not None and R_override > 0:
            R = R_override
        else:
            if coil_type == 'spiral':
                if material == "PCB":
                    R = CoilCalculator.calculate_spiral_resistance_pcb(
                        params.get('d_out', 0),
                        params.get('d_in', 0),
                        params.get('n', 1),
                        params.get('width', 2),
                        params.get('thickness', 0.035),
                        freq
                    )
                elif material == "利兹线":
                    R = CoilCalculator.calculate_litz_resistance(
                        params.get('d_out', 0),
                        params.get('d_in', 0),
                        params.get('n', 1),
                        params.get('n_strands', 100),
                        params.get('d_strand', 0.1),
                        freq
                    )
                else:  # 铜线、铜管
                    R = CoilCalculator.calculate_spiral_resistance_wire(
                        params.get('d_out', 0),
                        params.get('d_in', 0),
                        params.get('n', 1),
                        params.get('wire_diameter', 1.0),
                        freq,
                        material
                    )
            else:  # solenoid
                if material == "PCB":
                    R = CoilCalculator.calculate_solenoid_resistance_pcb(
                        params.get('diameter', 0),
                        params.get('length', 0),
                        params.get('n', 1),
                        params.get('thickness', 0.035),
                        freq
                    )
                elif material == "利兹线":
                    R = CoilCalculator.calculate_solenoid_litz_resistance(
                        params.get('diameter', 0),
                        params.get('length', 0),
                        params.get('n', 1),
                        params.get('n_strands', 100),
                        params.get('d_strand', 0.1),
                        freq
                    )
                else:
                    R = CoilCalculator.calculate_solenoid_resistance_wire(
                        params.get('diameter', 0),
                        params.get('length', 0),
                        params.get('n', 1),
                        params.get('wire_diameter', 1.0),
                        freq,
                        material
                    )

        # 计算品质因数
        Q = CoilCalculator.calculate_quality_factor(L, R, freq)

        return {'L': L, 'R': R, 'Q': Q}

    def update_3d_views(self, tx_params: dict, rx_params: dict, distance: float):
        """更新3D视图"""
        try:
            # 生成TX线圈网格
            tx_mesh = self.create_coil_mesh(tx_params, 0)  # z=0

            # 生成RX线圈网格
            rx_mesh = self.create_coil_mesh(rx_params, distance)  # z=distance

            # 更新TX面板的3D预览
            if self.tx_panel and self.tx_panel.viewer:
                self.tx_panel.update_3d_preview(tx_mesh)

            # 更新RX面板的3D预览
            if self.rx_panel and self.rx_panel.viewer:
                self.rx_panel.update_3d_preview(rx_mesh)
        except Exception as e:
            print(f"Error in update_3d_views: {e}")
            import traceback
            traceback.print_exc()

    def get_material_color(self, material: str) -> str:
        """
        根据材料获取对应的颜色

        参数：
            material: 材料类型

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

    def create_coil_mesh(self, params: dict, z_offset: float):
        """创建线圈网格"""
        try:
            coil_type = params['coil_type']
            material = params['material']

            # 根据材料选择颜色
            color = self.get_material_color(material)

            if coil_type == 'spiral':
                d_out = params.get('d_out', 0)
                d_in = params.get('d_in', 0)
                n = params.get('n', 1)

                # 检查参数有效性
                if d_out <= 0 or d_in <= 0 or n <= 0:
                    return None

                if material == "PCB":
                    width = params.get('width', 2)
                    thickness = params.get('thickness', 0.035)
                    mesh = CoilVisualizer.create_pcb_spiral_coil(
                        d_out, d_in, n, width, thickness, color, z_offset
                    )
                else:
                    wire_diameter = params.get('wire_diameter', 1.0)
                    if material == "利兹线":
                        wire_diameter = params.get('d_strand', 0.1) * 2  # 简化显示
                    mesh = CoilVisualizer.create_spiral_coil(
                        d_out, d_in, n, wire_diameter, color, z_offset
                    )
            else:  # solenoid
                diameter = params.get('diameter', 0)
                length = params.get('length', 0)
                n = params.get('n', 1)

                # 检查参数有效性
                if diameter <= 0 or length <= 0 or n <= 0:
                    return None

                wire_diameter = params.get('wire_diameter', 1.0)

                if material == "利兹线":
                    wire_diameter = params.get('d_strand', 0.1) * 2

                mesh = CoilVisualizer.create_solenoid_coil(
                    diameter, length, n, wire_diameter, color, z_offset
                )

            return mesh
        except Exception as e:
            print(f"Error in create_coil_mesh: {e}")
            return None

    # === 菜单动作处理 ===

    def on_file_new(self):
        """新建"""
        # TODO: 重置所有参数到默认值
        QMessageBox.information(self, tr("menu_file"), "New project (功能待实现)")

    def on_file_open(self):
        """打开"""
        # TODO: 打开保存的配置文件
        QMessageBox.information(self, tr("menu_file"), "Open file (功能待实现)")

    def on_file_save(self):
        """保存"""
        # TODO: 保存当前配置
        QMessageBox.information(self, tr("menu_file"), "Save file (功能待实现)")

    def on_file_save_as(self):
        """另存为"""
        # TODO: 另存为
        QMessageBox.information(self, tr("menu_file"), "Save as (功能待实现)")

    def on_file_export(self):
        """导出"""
        # TODO: 导出PDF报告
        QMessageBox.information(self, tr("menu_file"), "Export (功能待实现)")

    def on_view_reset_camera(self):
        """重置相机"""
        if self.tx_panel.viewer:
            self.tx_panel.viewer.plotter.reset_camera()
        if self.rx_panel.viewer:
            self.rx_panel.viewer.plotter.reset_camera()

    def set_camera_view(self, view_type: str):
        """设置相机视角"""
        # TODO: 实现不同视角的相机设置
        QMessageBox.information(self, tr("menu_view"), f"Camera view: {view_type} (功能待实现)")

    def on_tools_optimize(self):
        """优化工具"""
        QMessageBox.information(self, tr("menu_tools"), "Optimize tool (功能待实现)")

    def on_tools_compare(self):
        """对比工具"""
        QMessageBox.information(self, tr("menu_tools"), "Compare tool (功能待实现)")

    def on_settings_preferences(self):
        """偏好设置"""
        QMessageBox.information(self, tr("menu_settings"), "Preferences (功能待实现)")

    def change_language(self, lang: str):
        """切换语言"""
        Language.set_language(lang)

        # 重新翻译所有UI
        self.retranslate_ui()

        QMessageBox.information(
            self,
            "Language / 语言",
            f"Language changed to {Language.get_current().upper()}\n语言已切换为 {Language.get_current().upper()}"
        )

    def retranslate_ui(self):
        """重新翻译UI"""
        # 更新窗口标题
        self.setWindowTitle(f"{tr('app_name')} {tr('version')}")

        # 重新创建菜单栏
        self.menuBar().clear()
        self.setup_menubar()

        # 更新子面板
        self.tx_panel.retranslate_ui()
        self.rx_panel.retranslate_ui()
        # system_panel的retranslate_ui需要另外实现

    def closeEvent(self, event):
        """关闭事件"""
        # 关闭3D查看器
        if self.tx_panel.viewer:
            self.tx_panel.viewer.plotter.close()
        if self.rx_panel.viewer:
            self.rx_panel.viewer.plotter.close()

        event.accept()
