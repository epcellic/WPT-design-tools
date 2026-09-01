"""
WPT线圈设计工具 - 主程序入口 (V2版本)
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from legacy.v2.gui.main_window import MainWindowV2


def main():
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("WPT线圈设计工具")

    # 设置应用图标
    try:
        app.setWindowIcon(QIcon(str(PROJECT_ROOT / "assets" / "icon.png")))
    except:
        pass  # 图标文件不存在时忽略

    # 创建主窗口
    window = MainWindowV2()
    window.show()

    # 运行应用
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
