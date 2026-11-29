"""v1.7.7 回归守卫: 回复卡「回复」改豆包式「追问」。

用户要求照豆包改: 点追问后输入框上方出现引用条 (摘要 + ✕ + 追问
建议), 输入框不被改动; 发送时引用头拼进消息; 切换/新建/清空对话
都会清掉引用。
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


class AiAskTests(unittest.TestCase):
    def setUp(self):
        self.panel = ast.get_source_segment(SOURCE, _method("_build_ai_panel"))

    def test_quote_bar_machinery(self):
        for name in ("def set_quote(", "def clear_quote(", "def refresh_quote(", "def quote_suggest("):
            self.assertIn(name, self.panel)
        self.assertIn('quote_bar.pack(fill="x", before=brow)', self.panel)
        self.assertIn("quote_bar.pack_forget()", self.panel)

    def test_do_ask_sets_quote_not_input(self):
        self.assertIn("def do_ask(t=text):", self.panel)
        self.assertIn("set_quote(t)", self.panel)
        self.assertNotIn("def do_reply", self.panel)
        self.assertNotIn("inp.insert(\"1.0\", f\"【回复", self.panel)  # 旧行为: 引用头塞输入框, 已废弃

    def test_send_composes_and_clears(self):
        seg = ast.get_source_segment(SOURCE, _method("send"))
        self.assertIn('qhead = f"【追问: {q}】\\n"', seg)
        self.assertIn("disp = qhead + disp; hist_text = qhead + hist_text", seg)
        self.assertIn("clear_quote()", seg)

    def test_chat_switch_clears_quote(self):
        for fn in ("new_chat", "open_chat", "clear"):
            self.assertIn("clear_quote()", ast.get_source_segment(SOURCE, _method(fn)), fn)

    def test_quote_icon(self):
        self.assertIn("def _draw_quote(d", SOURCE)
        self.assertIn('"ask": _chip_icon(_draw_quote)', SOURCE)
        self.assertNotIn("def _draw_reply", SOURCE)  # VERSION 历史注释里提到旧名, 只查定义
        self.assertNotIn('"reply": _chip_icon(_draw_reply)', SOURCE)

    def test_ini_keys_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        for key in ("ai_ask_hint=", "ai_ask_explain=", "ai_ask_expand=", "ai_ask_example="):
            self.assertIn("\n" + key, "\n" + zh)
            self.assertIn("\n" + key, "\n" + en)


if __name__ == "__main__":
    unittest.main()
