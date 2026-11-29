"""v1.7.7 回归守卫: 智能回复风格可由用户逐条编辑 (系统设置)。

用户定版: 三条候选的风格各是一个可编辑文本框, 用户自己填
(风格名或一句话描述), 存 [AI] ReplyStyle1/2/3; 没改/留空回退
内置默认 (自然口语/礼貌稳妥/简短干练), 两条智能回复链路都走
_reply_prompt()。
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


class ReplyStylePromptTests(unittest.TestCase):
    """纯逻辑: 直接执行类方法验提示词 (不建窗口)"""
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_defaults_equal_base_prompt(self):
        f = self.App._reply_prompt_for_styles
        self.assertEqual(f("", "", ""), self.App._AI_REPLY_PROMPT)
        self.assertEqual(f("自然口语", "礼貌稳妥", "简短干练"), self.App._AI_REPLY_PROMPT)
        self.assertEqual(f(None, None, None), self.App._AI_REPLY_PROMPT)

    def test_custom_styles_injected_in_order(self):
        p = self.App._reply_prompt_for_styles("幽默风趣, 多用网络热梗", "正式书面, 像工作邮件", "只用三个字以内")
        self.assertIn("风格依次为: 1) 幽默风趣, 多用网络热梗 2) 正式书面, 像工作邮件 3) 只用三个字以内。", p)
        self.assertTrue(p.startswith("下面是一张聊天对话截图"))

    def test_partial_and_dirty_input(self):
        f = self.App._reply_prompt_for_styles
        p = f("热情\n洋溢", "", "")  # 换行被压平; 空的回退默认
        self.assertIn("1) 热情 洋溢 2) 礼貌稳妥 3) 简短干练", p)
        self.assertLessEqual(len(f("x" * 300, "", "")), len(self.App._AI_REPLY_PROMPT) + 260)


class ReplyStyleWiringTests(unittest.TestCase):
    def test_both_call_sites_use_dynamic_prompt(self):
        self.assertEqual(SOURCE.count('self._ai_chat_image(img, self._reply_prompt(), route="reply")'), 2)
        self.assertNotIn('self._ai_chat_image(img, self._AI_REPLY_PROMPT, route="reply")', SOURCE)

    def test_no_radio_leftovers(self):
        self.assertNotIn("_save_reply_style(", SOURCE.replace("_save_reply_styles(", ""))
        self.assertNotIn("_REPLY_STYLE_LINES", SOURCE)
        self.assertNotIn("ReplyStyle\", self._reply_style_var", SOURCE)

    def test_settings_three_entries(self):
        seg = ast.get_source_segment(SOURCE, _method("_build_settings_panel"))
        self.assertIn('self.t("ai_reply_style"', seg)
        self.assertIn("self._reply_style_vars = []", seg)
        self.assertIn("ttk.Entry(srow, textvariable=var, width=64)", seg)
        self.assertIn('sentry.bind("<FocusOut>", lambda _e: self._save_reply_styles())', seg)
        self.assertIn('sentry.bind("<Return>", lambda _e: self._save_reply_styles())', seg)

    def test_save_and_read(self):
        seg = ast.get_source_segment(SOURCE, _method("_save_reply_styles"))
        self.assertIn('self.cfg.set("AI", f"ReplyStyle{idx}", ', seg)
        seg = ast.get_source_segment(SOURCE, _method("_reply_style_text"))
        self.assertIn('f"ReplyStyle{idx}"', seg)
        self.assertIn('fallback=""', seg)

    def test_ini_keys_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        for key in ("ai_reply_style=", "ai_reply_style_nth="):
            self.assertIn("\n" + key, "\n" + zh)
            self.assertIn("\n" + key, "\n" + en)
        for gone in ("ai_reply_style_mixed=", "ai_reply_style_natural=", "ai_reply_style_polite=", "ai_reply_style_concise="):
            self.assertNotIn("\n" + gone, "\n" + zh)
            self.assertNotIn("\n" + gone, "\n" + en)


if __name__ == "__main__":
    unittest.main()
