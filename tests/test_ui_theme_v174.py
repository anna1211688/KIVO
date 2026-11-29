# -*- coding: utf-8 -*-
"""UI 一期 (苹果风统一) 守卫: _apply_theme 的关键样式决定不被改回去。"""
import ast, pathlib, unittest
SRC = pathlib.Path(__file__).resolve().parent.parent / "main.py"
TEXT = SRC.read_text(encoding="utf-8")
TREE = ast.parse(TEXT)

def _theme_src():
    for n in ast.walk(TREE):
        if isinstance(n, ast.FunctionDef) and n.name == "_apply_theme":
            return ast.get_source_segment(TEXT, n)
    raise AssertionError("_apply_theme missing")

class UiThemeV174Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.theme = _theme_src()

    def test_accent_button_is_flat(self):
        self.assertIn('relief="flat", borderwidth=0', self.theme)

    def test_outline_buttons_use_tint_fill(self):
        self.assertGreaterEqual(self.theme.count("UI_ACCENT_TINT"), 4)

    def test_no_hardcoded_scrollbar_or_tab_colors(self):
        for bad in ('"#DDE5EF"', '"#D8E6FA"', '"#E3EBF7"'):
            self.assertNotIn(bad, self.theme)

    def test_progressbar_styled_with_accent(self):
        self.assertIn('"TProgressbar"', self.theme)

    def test_secondary_hover_is_neutral(self):
        self.assertIn('("active", self.UI_SOFT)', self.theme)

if __name__ == "__main__":
    unittest.main()
