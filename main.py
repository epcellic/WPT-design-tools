"""WPT 线圈设计工具正式入口。

发布版本由 ``version.py`` 集中管理；入口文件名不再随版本变化。
"""
import sys
import os

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from PyQt6.QtWidgets import QApplication
from version import APP_NAME, APP_VERSION


def main():
    app = QApplication(sys.argv)
    # 默认跟随系统；用户可在“设置 → 外观”中仅对本次运行切换主题。
    # 主题状态只保存在内存，不读取或生成任何配置文件。
    from gui.theme import get_theme_controller
    theme_controller = get_theme_controller(app)

    # 先显示启动页，再导入较重的主窗口模块（其间接依赖PyVista，初始化耗时）
    from gui.splash_screen import SplashScreen
    splash = SplashScreen(APP_NAME, APP_VERSION)
    splash.show()
    app.processEvents()

    splash.set_stage("正在加载3D引擎")
    app.processEvents()
    from gui.main_window import MainWindow

    splash.set_stage("正在构建界面")
    app.processEvents()
    main_window = MainWindow(theme_controller=theme_controller)

    main_window.show()
    splash.close()

    sys.exit(app.exec())

if __name__ == '__main__':
    main()
