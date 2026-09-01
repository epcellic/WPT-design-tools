"""
3D线圈可视化查看器
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout
import pyvista as pv
from pyvistaqt import BackgroundPlotter


class Viewer3D(QWidget):
    """3D可视化查看器"""

    def __init__(self):
        super().__init__()
        self.plotter = None
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 创建PyVista后台绘图器 - 隐藏菜单栏
        self.plotter = BackgroundPlotter(
            window_size=(800, 600),
            show=False,
            menu_bar=False,          # 隐藏菜单栏
            toolbar=False            # 隐藏工具栏
        )

        # 添加到布局
        layout.addWidget(self.plotter.app_window)

        # 设置黑色背景
        self.plotter.set_background('black')

        # 添加网格
        self.plotter.show_grid(
            color='gray',
            show_xaxis=True,
            show_yaxis=True,
            show_zaxis=True,
            xtitle='X (mm)',
            ytitle='Y (mm)',
            ztitle='Z (mm)',
            grid='front',
            location='outer'
        )

        # 添加坐标轴
        self.plotter.add_axes(
            line_width=3,
            color='white',
            x_color='red',
            y_color='green',
            z_color='blue'
        )

    def update_scene(self, tx_mesh, rx_mesh):
        """
        更新3D场景

        参数：
            tx_mesh: TX线圈网格
            rx_mesh: RX线圈网格
        """
        if self.plotter is None:
            return

        # 清空现有对象
        self.plotter.clear()

        # 添加TX线圈（橙色）
        if tx_mesh is not None:
            self.plotter.add_mesh(
                tx_mesh,
                color='orange',
                line_width=3,
                label='TX Coil'
            )

        # 添加RX线圈（青色）
        if rx_mesh is not None:
            self.plotter.add_mesh(
                rx_mesh,
                color='cyan',
                line_width=3,
                label='RX Coil'
            )

        # 添加坐标轴
        self.plotter.add_axes()

        # 重置相机以适应所有对象
        self.plotter.reset_camera()

        # 刷新视图
        self.plotter.render()

    def closeEvent(self, event):
        """关闭事件"""
        if self.plotter is not None:
            self.plotter.close()
        event.accept()
