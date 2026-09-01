"""
启动页(Splash Screen) - v0.4新增
在主窗口（含3D引擎）初始化完成前显示，避免用户误以为程序卡死或重复启动
"""
import os
from PyQt6.QtWidgets import QSplashScreen
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont, QPen
from PyQt6.QtCore import Qt, QTimer


def _build_splash_pixmap(logo_path: str, app_name: str, version: str) -> QPixmap:
    """用logo+简约图形拼出启动页画布"""
    W, H = 480, 320
    canvas = QPixmap(W, H)
    canvas.fill(QColor(30, 30, 30))

    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # 外边框（简约装饰线）
    pen = QPen(QColor(42, 130, 218))
    pen.setWidth(2)
    painter.setPen(pen)
    painter.drawRect(4, 4, W - 8, H - 8)

    # Logo
    logo_size = 96
    if os.path.exists(logo_path):
        logo = QPixmap(logo_path).scaled(
            logo_size, logo_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        painter.drawPixmap((W - logo.width()) // 2, 40, logo)
    else:
        # 没有logo文件时，画一个简约的同心圆代替
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(42, 130, 218))
        painter.drawEllipse((W - logo_size) // 2, 40, logo_size, logo_size)
        painter.setBrush(QColor(30, 30, 30))
        painter.drawEllipse((W - logo_size) // 2 + 24, 64, logo_size - 48, logo_size - 48)

    # 应用名
    painter.setPen(QColor(255, 255, 255))
    font = QFont("Microsoft YaHei", 18, QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(0, 150, W, 40, Qt.AlignmentFlag.AlignCenter, app_name)

    # 版本号
    painter.setPen(QColor(160, 160, 160))
    font_small = QFont("Microsoft YaHei", 10)
    painter.setFont(font_small)
    painter.drawText(0, 190, W, 24, Qt.AlignmentFlag.AlignCenter, version)

    # 底部分隔线（状态文字将显示在下方区域）
    painter.setPen(QColor(70, 70, 70))
    painter.drawLine(30, 250, W - 30, 250)

    painter.end()
    return canvas


class SplashScreen(QSplashScreen):
    """带动态提示的启动页，用于指示程序仍在加载而非卡死"""

    def __init__(self, app_name: str, version: str):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        logo_path = os.path.join(base_dir, "assets", "icon.png")

        pixmap = _build_splash_pixmap(logo_path, app_name, version)
        super().__init__(pixmap)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        self._base_message = "正在启动"
        self._dot_count = 0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate_dots)
        self._timer.start(400)

        self._show_message(self._base_message)

    def _show_message(self, text: str):
        self.showMessage(
            text,
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            QColor(220, 220, 220)
        )

    def _animate_dots(self):
        self._dot_count = (self._dot_count + 1) % 4
        self._show_message(self._base_message + "." * self._dot_count)

    def set_stage(self, text: str):
        """更新当前加载阶段文字，并强制刷新绘制"""
        self._base_message = text
        self._dot_count = 0
        self._show_message(text)

    def close(self):
        self._timer.stop()
        super().close()
