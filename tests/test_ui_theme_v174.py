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

class UiPhase2Tests(unittest.TestCase):
    """UI 二期: 四个主面板的令牌收敛。"""
    @classmethod
    def setUpClass(cls): cls.src = TEXT

    def _span(self, startpat):
        lines = self.src.splitlines()
        s = next(i for i, l in enumerate(lines) if startpat in l)
        e = next(i for i in range(s + 1, len(lines)) if lines[i].startswith("    def "))
        return "\n".join(lines[s:e])

    def test_fx_refresh_is_text_link_not_boxed_button(self):
        self.assertNotIn("refresh_btn = ttk.Button(head", self._span("def _build_fx_panel"))
        self.assertIn('refr = tk.Label(head, text=self.t("fx_refresh"', self._span("def _build_fx_panel"))

    def test_clock_panel_no_hardcoded_white(self):
        self.assertNotIn('"#FFFFFF"', self._span("def _build_clock_panel"))
        self.assertNotIn('"#3D4756"', self._span("def _build_clock_panel"))

    def test_trans_panel_no_hardcoded_white(self):
        self.assertNotIn('"#FFFFFF"', self._span("def _build_texttrans_panel"))

    def test_ai_panel_danger_and_accent_are_tokens(self):
        self.assertNotIn('"#D9534F"', self.src)
        self.assertIn("SIDE_BG = self.UI_SIDE", self._span("def _build_ai_panel"))

class UiPhase3Tests(unittest.TestCase):
    """UI 三期: 其余面板/菜单/日历的令牌收敛。"""
    @classmethod
    def setUpClass(cls): cls.src = TEXT

    def _span(self, startpat):
        lines = self.src.splitlines()
        s = next(i for i, l in enumerate(lines) if startpat in l)
        e = next(i for i in range(s + 1, len(lines)) if lines[i].startswith("    def ") or lines[i].startswith("def "))
        return "\n".join(lines[s:e])

    def test_voice_panel_no_hardcoded_white(self):
        self.assertNotIn('"#FFFFFF"', self._span("def _build_voice_panel"))
        self.assertNotIn('"#FFFFFF"', self._span("def _voice_result_block"))

    def test_voice_textbox_soft_border(self):
        self.assertIn("highlightbackground=self.UI_BORDER", self._span("def _voice_result_block"))

    def test_popup_menu_tokens_but_chroma_key_kept(self):
        body = self._span("def _popup_menu")
        for bad in ('"#FFFFFF"', '"#D9E2EE"', '"#E4EAF2"', '"#EDF3FF"'):
            self.assertNotIn(bad, body)
        self.assertIn('"#FF00FE"', body)  # 圆角镂空色键, 不是颜色令牌, 不许动

    def test_calendar_cells_tokenized_today_text_kept(self):
        body = self._span("def _cal_render")
        self.assertIn("cellbg = self.UI_ACCENT if is_today else self.UI_SURFACE", body)
        self.assertIn('"#FFFFFF" if is_today', body)  # 今天格的白字在蓝底上, 保留
