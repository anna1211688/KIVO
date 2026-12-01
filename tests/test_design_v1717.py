"""v1.7.17 设计稿落地守卫: 警告语义令牌 + 设置页 iOS 开关样式。"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = (ROOT / "main.py").read_text(encoding="utf-8")


class TestWarningTokens(unittest.TestCase):
    def test_light_warning_tokens(self):
        self.assertIn('UI_WARNING = "#A15C00"', SRC)
        self.assertIn('UI_WARNING_BG = "#FFF3DC"', SRC)

    def test_dark_warning_tokens(self):
        self.assertIn('"UI_WARNING": "#FF9F0A"', SRC)
        self.assertIn('"UI_WARNING_BG": "#3D2E10"', SRC)


class TestSwitchStyle(unittest.TestCase):
    def test_switch_indicator_created(self):
        self.assertIn('st.element_create("Switch.indicator"', SRC)
        self.assertIn('st.layout("Switch.TCheckbutton"', SRC)

    def test_settings_toggles_use_switch(self):
        # 样式定义 2 处 (configure + layout) 之外, 设置页应有 10 处开关引用该样式
        self.assertGreaterEqual(SRC.count('style="Switch.TCheckbutton"'), 10)


if __name__ == "__main__":
    unittest.main()
