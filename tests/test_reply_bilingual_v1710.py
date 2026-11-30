# -*- coding: utf-8 -*-
"""v1.7.10: AI 智能回复双语显示回归测试 (用户要求: 候选显示双语, 按钮改复制原文/复制译文)。
_reply_pairs 行为测试 (桩 translate_text_to) + 三处渲染源码断言 (不再有粘贴按钮)。"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

import main as M

SRC = open("main.py", encoding="utf-8").read()


def seg(name, nxt):
    i = SRC.index(f"def {name}")
    j = SRC.index(f"def {nxt}", i)
    return SRC[i:j]


class ReplyPairsTests(unittest.TestCase):
    def _app(self, fn):
        app = M.App.__new__(M.App)
        app.translate_text_to = fn
        return app

    def test_pairs_translate_each(self):
        app = self._app(lambda text, target, **kw: {"Hello": "你好", "Thanks": "谢谢"}[text])
        self.assertEqual(app._reply_pairs(["Hello", "Thanks"], "zh-CN"),
                         [("Hello", "你好"), ("Thanks", "谢谢")])

    def test_same_as_original_dropped(self):
        app = self._app(lambda text, target, **kw: text)
        self.assertEqual(app._reply_pairs(["你好"], "zh-CN"), [("你好", "")])

    def test_failure_and_none_become_empty(self):
        def boom(text, target, **kw): raise RuntimeError("net")
        self.assertEqual(self._app(boom)._reply_pairs(["Hi"], "zh-CN"), [("Hi", "")])
        self.assertEqual(self._app(lambda t, tg, **kw: None)._reply_pairs(["Hi"], "zh-CN"), [("Hi", "")])

    def test_empty_candidates(self):
        app = self._app(lambda t, tg, **kw: "x")
        self.assertEqual(app._reply_pairs([], "zh-CN"), [])
        self.assertEqual(app._reply_pairs(None, "zh-CN"), [])

    def test_no_ai_fallback_for_translations(self):
        seen = []
        def rec(text, target, **kw):
            seen.append(kw); return "译"
        self._app(rec)._reply_pairs(["a"], "zh-CN")
        self.assertEqual(seen[0].get("ai_fallback"), False)


class RendererSourceTests(unittest.TestCase):
    def test_three_renderers_bilingual(self):
        for name, nxt in (("_show_reply_candidates", "_load_ai_chats"),
                          ("_ct_ai_reply", "_close_copy_trans"),
                          ("_result_ai_reply", "show_translate_compare")):
            s = seg(name, nxt)
            self.assertIn("tr_copy_orig", s, name)       # 复制原文按钮
            self.assertIn("tt_copy", s, name)            # 复制译文按钮
            self.assertNotIn("cmn_paste", s, name)       # 粘贴按钮已按用户要求去掉
            self.assertNotIn("paste_it", s, name)

    def test_flows_build_pairs(self):
        self.assertIn("self._reply_pairs(cands, self.trans_target())", seg("ai_smart_reply", "_show_reply_candidates"))
        ct = seg("_ct_ai_reply", "_close_copy_trans")
        self.assertIn("tgt = self._ct_lang_codes()[1]", ct)   # 目标语言主线程先取 (后台线程读 Tk 变量会抛错)
        self.assertIn("self._reply_pairs(cands, tgt)", ct)
        self.assertIn("self._reply_pairs(cands, self.trans_target())", seg("_result_ai_reply", "show_translate_compare"))

    def test_select_ai_copy_buttons(self):
        s = seg("_select_ai_add_copy", "_hex_to_rgb")
        self.assertIn("tr_copy_orig", s)                     # 复制原文 (划选原文)
        self.assertIn("tt_copy", s)                          # 翻译动作: 复制译文
        self.assertIn("select_ai_copy", s)                   # 其余动作: 复制结果
        run = seg("_select_ai_run", "_select_ai_add_copy")
        self.assertIn('action == "trans"', run)


if __name__ == "__main__":
    unittest.main()
