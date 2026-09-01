"""
主窗口UI
"""
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QSplitter, QTabWidget, QLabel, QPushButton)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from legacy.v1.gui.coil_panel import CoilPanel
from legacy.v1.gui.system_panel import SystemPanel
from gui.viewer_3d import Viewer3D


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("WPT线圈设计工具 v1.0")
        self.setGeometry(100, 100, 1600, 900)

        # 尝试设置图标
        try:
            self.setWindowIcon(QIcon("icon.png"))
        except:
            pass

        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # 创建水平分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：TX线圈参数面板
        self.tx_panel = CoilPanel("TX线圈参数", coil_id="TX")
        splitter.addWidget(self.tx_panel)

        # 中间：RX线圈参数面板
        self.rx_panel = CoilPanel("RX线圈参数", coil_id="RX")
        splitter.addWidget(self.rx_panel)

        # 右侧：系统参数和3D预览
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # 3D预览窗口
        self.viewer_3d = Viewer3D()
        right_layout.addWidget(self.viewer_3d, stretch=3)

        # 系统参数和计算结果面板
        self.system_panel = SystemPanel()
        right_layout.addWidget(self.system_panel, stretch=2)

        splitter.addWidget(right_widget)

        # 设置分割比例
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 1)

        main_layout.addWidget(splitter)

        # 连接信号
        self.connect_signals()

        # 初始更新
        self.update_visualization()
        self.update_calculations()

    def connect_signals(self):
        """连接所有信号"""
        # 参数变化时更新可视化和计算
        self.tx_panel.params_changed.connect(self.on_params_changed)
        self.rx_panel.params_changed.connect(self.on_params_changed)
        self.system_panel.params_changed.connect(self.on_params_changed)

    def on_params_changed(self):
        """参数改变时的处理"""
        self.update_visualization()
        self.update_calculations()

    def update_visualization(self):
        """更新3D可视化"""
        try:
            tx_params = self.tx_panel.get_parameters()
            rx_params = self.rx_panel.get_parameters()
            distance = self.system_panel.get_distance()

            self.viewer_3d.update_coils(tx_params, rx_params, distance)
        except Exception as e:
            print(f"可视化更新错误: {e}")

    def update_calculations(self):
        """更新所有计算"""
        try:
            tx_params = self.tx_panel.get_parameters()
            rx_params = self.rx_panel.get_parameters()
            system_params = self.system_panel.get_system_parameters()

            # 执行计算
            results = self.calculate_all_parameters(tx_params, rx_params, system_params)

            # 更新结果显示
            self.system_panel.update_results(results)

        except Exception as e:
            print(f"计算错误: {e}")

    def calculate_all_parameters(self, tx_params: dict, rx_params: dict,
                                 system_params: dict) -> dict:
        """
        计算所有参数

        返回：结果字典
        """
        from core.calculator import CoilCalculator

        freq = system_params['frequency'] * 1e6  # 转换为Hz
        distance = system_params['distance']

        results = {}

        # TX线圈计算
        tx_results = self.calculate_coil_parameters(tx_params, freq, 'TX')
        results['TX'] = tx_results

        # RX线圈计算
        rx_results = self.calculate_coil_parameters(rx_params, freq, 'RX')
        results['RX'] = rx_results

        # 耦合系数计算
        if tx_params['coil_type'] == 'spiral':
            d1_avg = (tx_params.get('d_out', 100) + tx_params.get('d_in', 50)) / 2
        else:
            d1_avg = tx_params.get('diameter', 100)

        if rx_params['coil_type'] == 'spiral':
            d2_avg = (rx_params.get('d_out', 100) + rx_params.get('d_in', 50)) / 2
        else:
            d2_avg = rx_params.get('diameter', 100)

        k = CoilCalculator.calculate_coupling_coefficient(d1_avg, d2_avg, distance)
        results['k'] = k

        # 互感
        M = CoilCalculator.calculate_mutual_inductance(
            tx_results['L'], rx_results['L'], k
        )
        results['M'] = M

        # 最大效率和最优负载
        eta_max, k_critical = CoilCalculator.calculate_maximum_efficiency(
            tx_results['Q'], rx_results['Q'], k
        )
        results['eta_max'] = eta_max * 100  # 转换为百分比

        R_opt = CoilCalculator.calculate_optimal_load(
            rx_results['L'], rx_results['R'], M, rx_results['Q'], freq
        )
        results['R_opt'] = R_opt

        return results

    def calculate_coil_parameters(self, params: dict, freq: float,
                                  coil_id: str) -> dict:
        """计算单个线圈的参数"""
        from core.calculator import CoilCalculator

        results = {}

        coil_type = params['coil_type']
        material = params['material']

        # 电感计算
        if coil_type == 'spiral':
            d_out = params.get('d_out', 100)
            d_in = params.get('d_in', 50)
            n = params.get('n', 10)

            L = CoilCalculator.calculate_spiral_inductance(d_out, d_in, n)

            # 电阻计算
            if material == 'PCB':
                w = params.get('width', 2)
                t = params.get('thickness', 0.035)
                R = CoilCalculator.calculate_spiral_resistance_pcb(
                    d_out, d_in, n, w, t, freq
                )
            elif material == '利兹线':
                n_strands = params.get('n_strands', 100)
                d_strand = params.get('d_strand', 0.1)
                R = CoilCalculator.calculate_litz_resistance(
                    d_out, d_in, n, n_strands, d_strand, freq, 'spiral'
                )
            else:  # 铜线或铜管
                d_wire = params.get('wire_diameter', 1.0)
                R = CoilCalculator.calculate_spiral_resistance_wire(
                    d_out, d_in, n, d_wire, freq, material
                )

        else:  # solenoid
            d = params.get('diameter', 50)
            l = params.get('length', 100)
            n = params.get('n', 20)

            L = CoilCalculator.calculate_solenoid_inductance(d, l, n)

            # 电阻计算
            if material == '利兹线':
                n_strands = params.get('n_strands', 100)
                d_strand = params.get('d_strand', 0.1)
                # 螺线管利兹线电阻（简化：使用螺旋线公式）
                R = CoilCalculator.calculate_litz_resistance(
                    d, d, n, n_strands, d_strand, freq, 'solenoid'
                )
            else:
                d_wire = params.get('wire_diameter', 1.0)
                R = CoilCalculator.calculate_solenoid_resistance_wire(
                    d, l, n, d_wire, freq, material
                )

        # 检查是否有置信内阻覆盖
        if 'R_override' in params and params['R_override'] is not None and params['R_override'] > 0:
            R = params['R_override']

        # Q值计算
        Q = CoilCalculator.calculate_quality_factor(L, R, freq)

        results['L'] = L
        results['R'] = R
        results['Q'] = Q

        return results
