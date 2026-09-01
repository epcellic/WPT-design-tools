import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from legacy.v1.gui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("WPT线圈设计工具")
    app.setOrganizationName("WPT Design")

    # 设置应用图标
    try:
        app.setWindowIcon(QIcon(str(PROJECT_ROOT / "assets" / "icon.png")))
    except:
        pass

    window = MainWindow()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
