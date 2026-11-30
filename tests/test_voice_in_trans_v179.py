"""v1.7.9 回归守卫: 语音翻译并入翻译中心 (用户要求)。

侧边栏不再有独立「语音翻译」项; 翻译中心面板里有 Notebook 两个页签
(文本翻译/语音翻译), 语音面板建在 Notebook 里; open_voice 打开的是
翻译中心并选中语音页签。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
METHODS = {n.name: n for n in APP.body if isinstance(n, ast.FunctionDef)}


class VoiceInTransTests(unittest.TestCase):
    def test_no_sidebar_voice_item(self):
        seg = ast.get_source_segment(SOURCE, METHODS["build_ui"])
        self.assertNotIn('_nav("voice"', seg)
        self.assertIn('_nav("trans"', seg)

    def test_texttrans_has_notebook_with_voice_tab(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_build_texttrans_panel"])
        self.assertIn("ttk.Notebook(panel)", seg)
        self.assertIn("self._tt_notebook = nb", seg)
        self.assertIn('nb.add(tt_main, text=self.t("text_translate", "文本翻译"))', seg)
        self.assertIn("self._build_voice_panel(nb)", seg)
        self.assertIn('nb.add(self._voice_panel, text=self.t("voice_title", "语音翻译"))', seg)
        self.assertIn('self.t("nav_trans", "翻译中心")', seg)

    def test_voice_build_takes_parent(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_build_voice_panel"])
        self.assertIn("def _build_voice_panel(self, parent=None)", SOURCE)
        self.assertIn("parent or self._content", seg)

    def test_show_voice_selects_tab(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_show_voice_panel"])
        self.assertIn("self._show_texttrans_panel()", seg)
        self.assertIn("nb.select(self._voice_panel)", seg)
        self.assertNotIn("before=self._status_sep", seg)
        seg = ast.get_source_segment(SOURCE, METHODS["open_voice"])
        self.assertNotIn('_nav_show("voice")', seg)


if __name__ == "__main__":
    unittest.main()
