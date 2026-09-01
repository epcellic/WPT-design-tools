"""仅在内存中生效的深色、浅色和跟随系统主题。"""

from __future__ import annotations

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication


THEME_SYSTEM = "system"
THEME_DARK = "dark"
THEME_LIGHT = "light"
THEME_MODES = {THEME_SYSTEM, THEME_DARK, THEME_LIGHT}


class ThemeController(QObject):
    """管理本次进程内的主题状态；不读写任何配置文件。"""

    theme_changed = pyqtSignal(str, str)

    def __init__(self, app: QApplication):
        super().__init__(app)
        self.app = app
        self.current_mode = THEME_SYSTEM
        self.resolved_mode = THEME_LIGHT
        native_window = self.app.palette().color(QPalette.ColorRole.Window)
        self._system_fallback_mode = (
            THEME_DARK if native_window.lightness() < 128 else THEME_LIGHT
        )
        self.app.setStyle("Fusion")
        hints = self.app.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(self._on_system_color_scheme_changed)
        self.apply(THEME_SYSTEM)

    def _system_mode(self) -> str:
        hints = self.app.styleHints()
        if hasattr(hints, "colorScheme"):
            scheme = hints.colorScheme()
            if scheme == Qt.ColorScheme.Dark:
                return THEME_DARK
            if scheme == Qt.ColorScheme.Light:
                return THEME_LIGHT
        return self._system_fallback_mode

    def _on_system_color_scheme_changed(self, _scheme) -> None:
        if self.current_mode == THEME_SYSTEM:
            self.apply(THEME_SYSTEM)

    def apply(self, mode: str) -> None:
        if mode not in THEME_MODES:
            raise ValueError(f"不支持的主题模式: {mode}")
        resolved = self._system_mode() if mode == THEME_SYSTEM else mode
        self.current_mode = mode
        self.resolved_mode = resolved
        self.app.setPalette(_build_palette(resolved))
        self.app.setStyleSheet(_build_stylesheet(resolved))
        self.theme_changed.emit(mode, resolved)


def _build_palette(resolved_mode: str) -> QPalette:
    palette = QPalette()
    if resolved_mode == THEME_DARK:
        colors = {
            QPalette.ColorRole.Window: QColor(53, 53, 53),
            QPalette.ColorRole.WindowText: QColor(245, 245, 245),
            QPalette.ColorRole.Base: QColor(25, 25, 25),
            QPalette.ColorRole.AlternateBase: QColor(53, 53, 53),
            QPalette.ColorRole.ToolTipBase: QColor(245, 245, 245),
            QPalette.ColorRole.ToolTipText: QColor(25, 25, 25),
            QPalette.ColorRole.Text: QColor(245, 245, 245),
            QPalette.ColorRole.Button: QColor(53, 53, 53),
            QPalette.ColorRole.ButtonText: QColor(245, 245, 245),
            QPalette.ColorRole.BrightText: QColor(255, 92, 92),
            QPalette.ColorRole.Link: QColor(74, 156, 255),
            QPalette.ColorRole.Highlight: QColor(42, 130, 218),
            QPalette.ColorRole.HighlightedText: QColor(255, 255, 255),
            QPalette.ColorRole.PlaceholderText: QColor(145, 145, 145),
        }
        disabled = QColor(130, 130, 130)
    else:
        colors = {
            QPalette.ColorRole.Window: QColor(245, 245, 245),
            QPalette.ColorRole.WindowText: QColor(32, 32, 32),
            QPalette.ColorRole.Base: QColor(255, 255, 255),
            QPalette.ColorRole.AlternateBase: QColor(238, 238, 238),
            QPalette.ColorRole.ToolTipBase: QColor(255, 255, 225),
            QPalette.ColorRole.ToolTipText: QColor(32, 32, 32),
            QPalette.ColorRole.Text: QColor(32, 32, 32),
            QPalette.ColorRole.Button: QColor(238, 238, 238),
            QPalette.ColorRole.ButtonText: QColor(32, 32, 32),
            QPalette.ColorRole.BrightText: QColor(180, 0, 0),
            QPalette.ColorRole.Link: QColor(0, 94, 184),
            QPalette.ColorRole.Highlight: QColor(42, 130, 218),
            QPalette.ColorRole.HighlightedText: QColor(255, 255, 255),
            QPalette.ColorRole.PlaceholderText: QColor(115, 115, 115),
        }
        disabled = QColor(145, 145, 145)
    for role, color in colors.items():
        palette.setColor(role, color)
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)
    return palette


def _build_stylesheet(resolved_mode: str) -> str:
    if resolved_mode == THEME_DARK:
        validation = ("#ffb3b3", "#4a1f1f", "#d9534f")
        warning_button = ("#4a3a14", "#5c4818")
        result_color = "#ffffff"
        secondary_color = "#a9a9a9"
    else:
        validation = ("#8b1e1e", "#fff0f0", "#d9534f")
        warning_button = ("#fff0c2", "#ffe29a")
        result_color = "#202020"
        secondary_color = "#666666"
    return f"""
        QLabel#validationBanner {{
            color: {validation[0]}; background: {validation[1]};
            border: 1px solid {validation[2]}; border-radius: 4px; padding: 6px;
        }}
        QPushButton#resultWarningButton {{
            background: transparent; border: none; padding: 0;
        }}
        QPushButton#resultWarningButton:hover {{
            background: {warning_button[0]}; border-radius: 4px;
        }}
        QPushButton#resultWarningButton:pressed {{
            background: {warning_button[1]}; border-radius: 4px;
        }}
        QLabel[themeRole="resultValue"] {{
            color: {result_color}; background: transparent; padding: 5px;
            border: none; min-width: 100px;
        }}
        QLabel[themeRole="secondaryText"] {{ color: {secondary_color}; font-size: 11px; }}
    """


_controller: ThemeController | None = None


def get_theme_controller(app: QApplication | None = None) -> ThemeController:
    global _controller
    if _controller is None:
        application = app or QApplication.instance()
        if application is None:
            raise RuntimeError("创建主题控制器前必须先创建 QApplication")
        _controller = ThemeController(application)
    return _controller
