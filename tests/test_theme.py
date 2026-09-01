"""运行时主题切换测试；不需要也不允许配置文件。"""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import QApplication

from gui.theme import THEME_DARK, THEME_LIGHT, THEME_SYSTEM, ThemeController


class ThemeControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.controller = ThemeController(self.app)

    def test_dark_and_light_palettes_switch_in_memory(self):
        self.controller.apply(THEME_DARK)
        dark_lightness = self.app.palette().color(QPalette.ColorRole.Window).lightness()
        self.controller.apply(THEME_LIGHT)
        light_lightness = self.app.palette().color(QPalette.ColorRole.Window).lightness()
        self.assertLess(dark_lightness, 128)
        self.assertGreater(light_lightness, 128)
        self.assertEqual(self.controller.current_mode, THEME_LIGHT)

    def test_system_mode_remains_selected_after_resolution(self):
        self.controller.apply(THEME_SYSTEM)
        self.assertEqual(self.controller.current_mode, THEME_SYSTEM)
        self.assertIn(self.controller.resolved_mode, {THEME_DARK, THEME_LIGHT})

    def test_unknown_theme_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "不支持的主题模式"):
            self.controller.apply("sepia")


if __name__ == "__main__":
    unittest.main()
