"""v1.7.7 回归守卫: 复制即译自动模式 (用户追加要求)。

在原 F11 热键之外加自动模式: 开关 [Translate] CopyTransAuto (默认关),
开后在别的软件里复制文字即在光标旁弹卡翻译, 不用按键。实现与剪贴板
历史共用 800ms tick; 本程序自己的复制/KIVO 前台/纯数字符号/过短过长
都不弹。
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


class AutoTextOkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_ok_cases(self):
        for t in ("你好", "hi", "Hello world", "明天开会", "a" * 2000):
            self.assertTrue(self.App._ct_auto_text_ok(t), t[:20])

    def test_reject_cases(self):
        for t in ("", "  ", "a", "好", "12", "3.14", "100%", "!!!", "a" * 2001, None):
            self.assertFalse(self.App._ct_auto_text_ok(t), repr(t)[:20])


class AutoWiringTests(unittest.TestCase):
    def test_tick_shared_and_gated(self):
        seg = ast.get_source_segment(SOURCE, _method("_clipboard_tick"))
        self.assertIn("if self._clip_loop_active():", seg)
        self.assertIn('if getattr(self, "_clip_watch_on", False):', seg)  # 历史只在历史开时记
        self.assertIn("if self._ct_auto_enabled():", seg)
        self.assertIn("self._ct_auto_maybe(content)", seg)

    def test_loop_active_either_switch(self):
        seg = ast.get_source_segment(SOURCE, _method("_clip_loop_active"))
        self.assertIn('getattr(self, "_clip_watch_on", False)', seg)
        self.assertIn("self._ct_auto_enabled()", seg)
        seg = ast.get_source_segment(SOURCE, _method("_init_clipboard_watch"))
        self.assertIn("if self._ct_auto_enabled():", seg)  # 历史关着也要为自动模式起轮询

    def test_maybe_guards(self):
        seg = ast.get_source_segment(SOURCE, _method("_ct_auto_maybe"))
        self.assertIn("self._foreground_is_self()", seg)
        self.assertIn('getattr(self, "_ct_auto_last", None)', seg)
        self.assertIn("self._copy_trans_start(text, px, py)", seg)  # 与 F11 同一条翻译链路

    def test_enabled_needs_both_switches(self):
        seg = ast.get_source_segment(SOURCE, _method("_ct_auto_enabled"))
        self.assertIn('"CopyTrans"', seg)
        self.assertIn('"CopyTransAuto", fallback="0"', seg)

    def test_ui_toggle_and_save(self):
        # v1.7.9: 开关 UI 从翻译中心搬到系统设置「翻译服务设置」区, 守卫跟着看设置面板
        seg = ast.get_source_segment(SOURCE, _method("_build_settings_panel")) if any(
            isinstance(n, ast.FunctionDef) and n.name == "_build_settings_panel" for n in ast.walk(APP)) else SOURCE
        self.assertIn('self.t("tt_copy_auto"', seg)
        self.assertIn("command=self._copy_auto_toggle", seg)
        seg = ast.get_source_segment(SOURCE, _method("_copy_auto_toggle"))
        self.assertIn('self.cfg.set("Translate", "CopyTransAuto"', seg)
        self.assertIn("self._start_clip_loop()", seg)

    def test_backup_whitelist(self):
        self.assertIn('"CopyTrans", "CopyTransAuto",', SOURCE)

    def test_ini_keys_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        self.assertIn("\ntt_copy_auto=", "\n" + zh)
        self.assertIn("\ntt_copy_auto=", "\n" + en)


if __name__ == "__main__":
    unittest.main()
