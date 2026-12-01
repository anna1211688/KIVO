# -*- coding: utf-8 -*-
"""v1.7.19 守卫: 全功能默认简体中文 + 初始窗口 1/2 宽 x 2/3 高 (用户定版)。"""
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()


def _load_app():
    spec = importlib.util.spec_from_file_location("kivo_main_v1719", os.path.join(ROOT, "main.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


class TestSimplifiedDefaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.App = _load_app()

    def test_lang_directive_constant(self):
        self.assertIn("简体中文", self.App._AI_LANG_DIRECTIVE)
        self.assertIn("繁体中文", self.App._AI_LANG_DIRECTIVE)  # 仅用户明确要求时才用繁体

    def test_chat_paths_inject_directive(self):
        # 普通发送 + 继续生成两条路径都必须注入全局语言规则
        self.assertEqual(SOURCE.count("self._AI_LANG_DIRECTIVE}] + msgs"), 2)

    def test_builtin_general_preset_simplified(self):
        gen = next(p for p in self.App._BUILTIN_PROMPTS if p["title"] == "通用助手")
        self.assertIn("简体中文", gen["prompt"])

    def test_image_translate_prompt_simplified(self):
        self.assertIn("翻译成简体中文", self.App._AI_TRANSLATE_PROMPT)

    def test_reply_prompts_simplified(self):
        self.assertIn("简体中文", self.App._AI_REPLY_PROMPT)
        custom = self.App._reply_prompt_for_styles("幽默", "", "")
        self.assertIn("简体中文", custom)
        text = self.App._reply_text_prompt_for_styles("", "", "", "在吗")
        self.assertIn("简体中文", text)

    def test_select_ai_prompts_simplified(self):
        f = self.App._select_ai_prompt
        stub = object()
        self.assertIn("简体中文", f(stub, "trans", "hello world"))
        self.assertIn("英文", f(stub, "trans", "你好世界"))
        for action in ("polish", "summary", "explain", "tone"):
            self.assertIn("简体中文", f(stub, action, "测试内容"))

    def test_title_and_summary_prompts_simplified(self):
        self.assertIn("用简体中文生成一个不超过 12 个字的简短标题", SOURCE)
        self.assertIn("请用简体中文把下面的早期对话压缩成简短要点", SOURCE)

    def test_vision_translate_fallback_simplified(self):
        self.assertIn("否则翻译成简体中文", SOURCE)


class TestInitialWindowSize(unittest.TestCase):
    def test_fit_formula_half_by_two_thirds(self):
        self.assertIn("int(sw * 0.5)", SOURCE)
        self.assertIn("int(sh * 2 / 3)", SOURCE)
        self.assertNotIn("int(sw * 0.8)", SOURCE)
        self.assertNotIn("int(sh * 0.85)", SOURCE)


if __name__ == "__main__":
    unittest.main()


class TestReplyCopyButtonOrder(unittest.TestCase):
    """候选行按钮顺序 (用户要求): 复制原文在左、复制译文在右。
    三处渲染都是 pack(side="right"), 先建的贴最右 —— 故源码里 tt_copy 必须先于 tr_copy_orig 出现。"""

    def _seg(self, start, nxt):
        i = SOURCE.index("def " + start)
        return SOURCE[i:SOURCE.index(nxt, i)]

    def test_all_three_renderers_swapped(self):
        for name, nxt in (("_show_reply_candidates", "_load_ai_chats"),
                          ("_ct_ai_reply", "_close_copy_trans"),
                          ("_result_ai_reply", "show_translate_compare")):
            s = self._seg(name, nxt)
            self.assertLess(s.index('"tt_copy"'), s.index('"tr_copy_orig"'), name)


class TestMainViewScrollable(unittest.TestCase):
    """v1.7.19 定版: 主界面可滚动 + 初始高度 2/3 不再被内容需求顶住。"""

    def test_main_canvas_wraps_body(self):
        self.assertIn("self._main_cv = _mcv", SOURCE)
        self.assertIn("body = _minner", SOURCE)  # build_ui 后续卡片建到画布内层
        self.assertIn("def _main_wheel", SOURCE)
        seg = SOURCE[SOURCE.index("def _show_main_view"):SOURCE.index("def _build_ai_panel")]
        self.assertIn("_main_wheel_bind()", seg)  # 回主界面时重绑滚轮

    def test_fit_height_not_blocked_by_content(self):
        self.assertIn("max(500, int(sh * 2 / 3))", SOURCE)
        self.assertNotIn("max(req_h, int(sh * 2 / 3))", SOURCE)
