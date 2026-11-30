"""v1.7.9 回归守卫: 翻译功能开关搬进系统设置 (用户要求)。

启用AI翻译/启用迷你翻译/启用复制即译/复制即自动翻译四个开关从翻译中心
顶栏移到系统设置「翻译服务设置」区; 变量改在 __init__ 统一建
(_init_trans_toggle_vars), 不再跟翻译中心面板懒建。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
METHODS = {n.name: n for n in APP.body if isinstance(n, ast.FunctionDef)}


class TogglesInSettingsTests(unittest.TestCase):
    def test_no_toggles_left_in_translation_center(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_build_texttrans_panel"])
        for key in ("tt_use_ai", "tt_mini_on", "tt_copy_on", "tt_copy_auto"):
            self.assertNotIn(f'self.t("{key}"', seg)
        self.assertNotIn("Checkbutton(ctrl", seg)

    def test_toggles_in_settings_translate_section(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_build_settings_panel"])
        for key, cmd in (("tt_use_ai", "_tt_ai_toggle"), ("tt_mini_on", "_mini_on_toggle"),
                         ("tt_copy_on", "_copy_on_toggle"), ("tt_copy_auto", "_copy_auto_toggle")):
            self.assertIn(f'self.t("{key}"', seg)
            self.assertIn(f"command=self.{cmd}", seg)

    def test_vars_built_at_startup(self):
        seg = ast.get_source_segment(SOURCE, METHODS["__init__"])
        self.assertIn("self._init_trans_toggle_vars()", seg)
        seg = ast.get_source_segment(SOURCE, METHODS["_init_trans_toggle_vars"])
        for var in ("_tt_ai_var", "_mini_on_var", "_copy_on_var", "_copy_auto_var"):
            self.assertIn(f"self.{var} = tk.IntVar", seg)


if __name__ == "__main__":
    unittest.main()
