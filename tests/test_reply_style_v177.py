"""v1.7.7 回归守卫: 智能回复风格设置 (系统设置里三选一 + 混合)。

用户要求: 系统设置里给 AI 智能回复加自定义设置, 三种回复风格可选。
实现: [AI] ReplyStyle = mixed(默认, 3 条各一种)/natural/polite/concise;
_reply_prompt_for 按风格拼提示词, 两条智能回复链路都走 _reply_prompt()。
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

    def test_mixed_and_unknown_use_base_prompt(self):
        self.assertEqual(self.App._reply_prompt_for("mixed"), self.App._AI_REPLY_PROMPT)
        self.assertEqual(self.App._reply_prompt_for("bogus"), self.App._AI_REPLY_PROMPT)
        self.assertEqual(self.App._reply_prompt_for(""), self.App._AI_REPLY_PROMPT)

    def test_single_styles(self):
        for key, word in (("natural", "自然口语"), ("polite", "礼貌稳妥"), ("concise", "简短干练")):
            p = self.App._reply_prompt_for(key)
            self.assertIn("3 条全部使用同一种风格", p)
            self.assertIn(word, p)
            self.assertTrue(p.startswith("下面是一张聊天对话截图"))


class ReplyStyleWiringTests(unittest.TestCase):
    def test_both_call_sites_use_dynamic_prompt(self):
        self.assertEqual(SOURCE.count('self._ai_chat_image(img, self._reply_prompt(), route="reply")'), 2)
        self.assertNotIn('self._ai_chat_image(img, self._AI_REPLY_PROMPT, route="reply")', SOURCE)

    def test_settings_row(self):
        seg = ast.get_source_segment(SOURCE, _method("_build_settings_panel"))
        self.assertIn('self.t("ai_reply_style"', seg)
        self.assertIn("self._reply_style_var = tk.StringVar(value=self._reply_style())", seg)
        for val in ('"mixed"', '"natural"', '"polite"', '"concise"'):
            self.assertIn(f"value={val}" if False else val, seg)
        self.assertIn("command=self._save_reply_style", seg)

    def test_save_and_read(self):
        seg = ast.get_source_segment(SOURCE, _method("_save_reply_style"))
        self.assertIn('self.cfg.set("AI", "ReplyStyle", self._reply_style_var.get())', seg)
        seg = ast.get_source_segment(SOURCE, _method("_reply_style"))
        self.assertIn('fallback="mixed"', seg)

    def test_ini_keys_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        for key in ("ai_reply_style=", "ai_reply_style_mixed=", "ai_reply_style_natural=",
                    "ai_reply_style_polite=", "ai_reply_style_concise="):
            self.assertIn("\n" + key, "\n" + zh)
            self.assertIn("\n" + key, "\n" + en)


if __name__ == "__main__":
    unittest.main()
