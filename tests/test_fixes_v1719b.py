# -*- coding: utf-8 -*-
"""v1.7.19 三处实测修复守卫: 截图翻译 AI 回复走文字通道 / 迷你翻译复制原文 / 划词 AI FocusOut 误杀+智能回复。"""
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()


def _load_app():
    spec = importlib.util.spec_from_file_location("kivo_main_v1719b", os.path.join(ROOT, "main.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


def _seg(start, nxt):
    i = SOURCE.index("def " + start)
    return SOURCE[i:SOURCE.index(nxt, i)]


class TestResultReplyTextChannel(unittest.TestCase):
    def test_signature_and_callers_pass_text(self):
        import inspect
        App = _load_app()
        self.assertIn("text", inspect.signature(App._result_ai_reply).parameters)
        self.assertIn("_result_ai_reply(orig, win, reply_box, busy_var, text=orig_txt)", SOURCE)
        self.assertIn("_result_ai_reply(orig, bar, reply_box, busy_var, place, text=orig_txt)", SOURCE)
        self.assertIn("on_layout, text=text)", SOURCE)  # 换一批沿用文字通道

    def test_work_uses_hybrid_channel(self):
        s = _seg("_result_ai_reply", "show_translate_compare")
        self.assertIn("if text and img is not None:", s)  # 混合通道优先: 截图+原文一起发
        self.assertIn("self._reply_anchor_prompt(text)", s)
        self.assertIn("elif text:", s)  # 没图才纯文字
        self.assertIn("self._reply_text_prompt(text)", s)
        self.assertIn("self._ai_chat_image(img, self._reply_prompt(), route=\"reply\")", s)  # 没原文才纯看图
        self.assertIn("def _reply_anchor_prompt", SOURCE)
        self.assertIn("不要被截图里的软件界面文字带偏", SOURCE)


class TestMiniTransCopyOrig(unittest.TestCase):
    def test_button_and_method(self):
        self.assertIn("def _mini_trans_copy_orig", SOURCE)
        self.assertIn('text=self.t("tr_copy_orig", "复制原文"), command=lambda: self._mini_trans_copy_orig()', SOURCE)

    def test_status_key_in_both_inis(self):
        for ini in ("Chinese.ini", "English.ini"):
            txt = open(os.path.join(ROOT, ini), encoding="utf-8").read()
            self.assertIn("tt_copied_orig=", txt, ini)


class TestSelectAiFixes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.App = _load_app()

    def test_actions_include_reply(self):
        self.assertEqual(len(self.App._SELECT_AI_ACTIONS), 6)
        self.assertIn(("reply", "智能回复"), self.App._SELECT_AI_ACTIONS)

    def test_focusout_deferred_not_naive(self):
        self.assertNotIn('win.bind("<FocusOut>", lambda e: win.destroy())', SOURCE)
        s = _seg("_select_ai_show", "def _select_ai_run")
        self.assertIn("after(150", s)
        self.assertIn("focus_get()", s)
        self.assertIn("winfo_pointerxy", s)  # 焦点查询不可靠时用指针位置兜底

    def test_reply_flow_methods(self):
        self.assertIn("def _select_ai_reply", SOURCE)
        self.assertIn("def _select_ai_render_reply", SOURCE)
        s = _seg("_select_ai_run", "_select_ai_clear_reply")
        self.assertIn('if action == "reply":', s)


if __name__ == "__main__":
    unittest.main()


class TestSelectAiCloseIcon(unittest.TestCase):
    def test_close_icon_top_right(self):
        s = _seg("_select_ai_show", "def _select_ai_run")
        self.assertIn('_sel_x = self._make_x_label(_sel_head', s)  # v1.7.31: 文字 ✕ 换 Lucide 图 (位置/行为不变)
        self.assertIn('_sel_x.bind("<Button-1>", lambda e: win.destroy())', s)
        self.assertIn('_sel_x.pack(side="right")', s)


class TestSelectAiCopyButton(unittest.TestCase):
    def test_header_copy_button(self):
        s = _seg("_select_ai_show", "def _select_ai_run")
        self.assertIn("_sel_cp", s)
        self.assertIn('self.t("cmn_copy", "复制")', s)
        self.assertIn('state.get("answer") or state["text"]', s)
        self.assertIn('state["answer"] = answer', SOURCE)  # 出结果时记答案供它复制
