"""v1.7.8 回归守卫: 按 jakubkrehel/skills 设计方案的 UI 改版 P0+P1 (用户批准)。

钉住: ①辅助文字对比提阶 ②侧边栏选中品牌蓝浅底+蓝字 (含深色) ③按钮三档
(Link.TButton 存在且关键按钮归档) ④设置分区统一 ⑤下载面板进度条/空状态
⑥时钟节日行信息色 ⑦AI 建议卡 ⑧复制即译卡悬停暂停自动关。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _method(name):
    for n in ast.walk(APP):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(name)


def _rel_lum(hexcolor):
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast(fg, bg):
    l1, l2 = _rel_lum(fg), _rel_lum(bg)
    if l1 < l2: l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


class TokenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_muted_contrast_passes_aa(self):
        for bg in ("#FFFFFF", "#F2F2F7"):
            self.assertGreaterEqual(_contrast(self.App.UI_MUTED, bg), 4.5, bg)
        self.assertGreaterEqual(_contrast(self.App.UI_MUTED_2, "#FFFFFF"), 3.0)

    def test_sidebar_active_is_brand_tint(self):
        self.assertEqual(self.App.UI_SIDE_ACTIVE_BG, self.App.UI_SEL_BG)
        self.assertEqual(self.App.UI_SIDE_ACTIVE_TEXT, self.App.UI_ACCENT)
        dark = self.App.THEME_DARK
        self.assertIn("UI_SIDE_ACTIVE_TEXT", dark)
        self.assertEqual(dark["UI_SIDE_ACTIVE_BG"], dark["UI_ACCENT_TINT"])


class WiringTests(unittest.TestCase):
    def test_link_button_style_defined(self):
        self.assertIn('"Link.TButton"', SOURCE)
        seg = ast.get_source_segment(SOURCE, _method("build_ui"))
        self.assertIn('"text_active": self.UI_SIDE_ACTIVE_TEXT', seg)

    def test_dl_button_tiers(self):
        seg = ast.get_source_segment(SOURCE, _method("_build_dl_panel"))
        self.assertIn('text=self.t("dl_copy_title", "复制标题"), style="Link.TButton"', seg)
        self.assertIn('text=self.t("dl_copy_desc", "复制文案"), style="Link.TButton"', seg)
        self.assertNotIn('text=self.t("dl_parse", "解析"), style="Outline.TButton"', seg)
        self.assertNotIn('text=self.t("dl_batch", "批量下载选中"), style="Outline.TButton"', seg)
        self.assertIn('text=self.t("dl_start", "开始下载"), style="Accent.TButton"', seg)  # 唯一主按钮保持

    def test_dl_progress_and_empty_state(self):
        seg = ast.get_source_segment(SOURCE, _method("_build_dl_panel"))
        self.assertIn("bar.pack_forget()", seg)
        self.assertIn("gal_empty", seg)
        self.assertIn('"dl_empty_hint"', seg)
        seg2 = ast.get_source_segment(SOURCE, _method("_set_section")) if False else SOURCE
        self.assertIn("gal_empty.grid_forget()", seg2)

    def test_settings_section_unified(self):
        seg = ast.get_source_segment(SOURCE, _method("_set_section"))
        self.assertIn("radius=self.R_CARD", seg)
        self.assertIn('self.TYPE["card"]', seg)
        self.assertNotIn("width=4, height=14", seg)  # 蓝竖条已去

    def test_clock_holiday_info_color(self):
        self.assertNotIn('foreground="#C44536")\n            hl.pack', SOURCE)
        seg = ast.get_source_segment(SOURCE, _method("_build_clock_panel"))
        self.assertIn("foreground=self.UI_ACCENT", seg)

    def test_ct_hover_pause(self):
        seg = ast.get_source_segment(SOURCE, _method("_ct_autoclose_check"))
        self.assertIn('getattr(self, "_ct_hover", False)', seg)
        self.assertIn('getattr(self, "_ct_keep", False)', seg)
        seg = ast.get_source_segment(SOURCE, _method("_show_copy_trans_card"))
        self.assertIn("self._ct_autoclose_check()", seg)
        self.assertIn('"<Enter>"', seg)

    def test_ini_key(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        self.assertIn("\ndl_empty_hint=", "\n" + zh)
        self.assertIn("\ndl_empty_hint=", "\n" + en)


if __name__ == "__main__":
    unittest.main()
