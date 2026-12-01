# -*- coding: utf-8 -*-
"""v1.7.22 守卫: 全软件文本可划选复制 — 只读 Text 助手/按键白名单/汽泡与各结果框接线/列表 Ctrl+C。"""
import ast
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()


def _load_app():
    spec = importlib.util.spec_from_file_location("kivo_main_v1722", os.path.join(ROOT, "main.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


class TestRoKeyAllows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.App = _load_app()

    def test_copy_and_select_all_allowed(self):
        A = self.App._ro_key_allows
        self.assertTrue(A("c", 0x4))
        self.assertTrue(A("C", 0x4))
        self.assertTrue(A("a", 0x4))
        self.assertTrue(A("Insert", 0x4))

    def test_typing_blocked(self):
        A = self.App._ro_key_allows
        for ks in ("c", "x", "v", "a", "Return", "BackSpace", "Delete", "space", "1"):
            self.assertFalse(A(ks, 0), ks)

    def test_navigation_allowed(self):
        A = self.App._ro_key_allows
        for ks in ("Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next"):
            self.assertTrue(A(ks, 0), ks)


class TestWiring(unittest.TestCase):
    def test_helpers_exist(self):
        for name in ("_make_readonly_text", "_ro_key_allows", "_tree_copy_bind", "_sel_ans_set"):
            self.assertIn("def %s" % name, SOURCE)

    def test_bubbles_use_embedded_text(self):
        tree = ast.parse(SOURCE)
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_build_ai_panel")
        seg = ast.get_source_segment(SOURCE, fn)
        self.assertNotIn("create_text(padx, pady", seg)          # 用户气泡旧画法已除
        self.assertNotIn('create_text(13, 9', seg)               # AI 卡片旧画法已除
        self.assertGreaterEqual(seg.count("_make_readonly_text"), 2)

    def test_no_disabled_display_boxes(self):
        self.assertNotIn('ot.configure(state="disabled")', SOURCE)
        self.assertNotIn('highlightcolor=self.UI_BORDER, state="disabled")', SOURCE)

    def test_lists_have_ctrl_c(self):
        self.assertGreaterEqual(SOURCE.count("_tree_copy_bind("), 3)  # 定义 1 + 接线 >=2 (实际 3 处接线)
        self.assertIn('hlist.bind("<Control-c>", hist_copy)', SOURCE)

    def test_select_ai_answer_is_text(self):
        self.assertNotIn('ans = tk.Label(state["body"]', SOURCE)
        self.assertGreaterEqual(SOURCE.count("self._sel_ans_set(win, ans"), 6)


if __name__ == "__main__":
    unittest.main()
