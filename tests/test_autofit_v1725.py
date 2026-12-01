# -*- coding: utf-8 -*-
"""v1.7.25 守卫: 浮动窗按内容定尺寸 (用户要求)。
源码接线断言 + Xvfb 真构建行为 (划词窗长候选不再被 480 裁掉、超高出滚动条;
复制即译卡中文长译文按真实折行定高; 迷你翻译有 AI 智能回复且能渲染候选)。"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"),
           encoding="utf-8").read()


def _seg(name, nxt=None):
    i = SRC.index("def %s" % name)
    j = SRC.index("\n    def ", i + 10) if nxt is None else SRC.index("def %s" % nxt, i)
    return SRC[i:j]


class TestWiring(unittest.TestCase):
    def test_select_window_scrollable_fit(self):
        show = _seg("_select_ai_show")
        self.assertIn("tk.Canvas", show)
        self.assertIn("win._sel_canvas", show)
        self.assertIn("self._sel_fit(win)", show)
        fit = _seg("_sel_fit")
        self.assertIn("winfo_reqheight", fit)
        self.assertIn("0.88", fit)  # 上限屏幕 88%
        self.assertNotIn("h = 480", _seg("_select_ai_reply"))  # 固定 480 已删
        self.assertIn("self._sel_fit(win)", _seg("_select_ai_render_reply"))

    def test_char_wrap_for_cjk(self):
        # ot / _ct_tran / _mt_in / _mt_out / 划词结果框 x2: wrap=word 对无空格中文不断行会横向裁掉
        self.assertGreaterEqual(SRC.count('wrap="char"'), 6)

    def test_fit_text_lines_wiring(self):
        self.assertIn("self._fit_text_lines(self._ct_tran, 10)", _seg("_copy_trans_fill"))
        self.assertIn("self._fit_text_lines(self._mt_out, 10)", _seg("_mini_trans_go"))

    def test_mini_trans_has_ai_reply(self):
        self.assertIn("def _mt_ai_reply", SRC)
        self.assertIn("command=self._mt_ai_reply", _seg("_build_mini_translate"))
        self.assertIn("_mt_reply_box", _seg("_build_mini_translate"))


@unittest.skipUnless(os.environ.get("DISPLAY"), "需要显示环境 (Xvfb)")
class TestBehavior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import main
        cls.app = main.App()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        try: cls.app.destroy()
        except Exception: pass

    def _pump_until(self, cond, timeout=5.0):
        # App 自己有 after 驱动的 _ui_queue 消费者, 测试只需持续 update 等条件成立
        end = time.time() + timeout
        while time.time() < end:
            self.app.update()
            if cond(): return True
            time.sleep(0.05)
        return cond()

    def test_select_window_grows_past_480_and_scrolls_when_huge(self):
        app = self.app
        app._select_ai_show("Given the rapid development of technology, how do you think?")
        app.update_idletasks()
        win = [w for w in app.winfo_children() if str(w.winfo_class()) == "Toplevel"][-1]
        state = {"body": win._sel_inner, "text": "x"}
        long_c = ("I believe that even if a child doesn't have formal education, they can still "
                  "learn and adapt to society through observation and interaction with others.")
        pairs = [(long_c, "我相信, 即使孩子没有接受过正规教育, 他们仍然可以通过观察与他人的互动来学习和适应社会。")] * 3
        app._select_ai_render_reply(win, state, pairs)
        app.update_idletasks()
        self.assertGreater(win.winfo_height(), 480)  # 旧固定高会把第 2 条译文裁掉
        huge = [(long_c, "译文很长很长很长很长很长很长很长很长很长很长很长很长很长很长很长很长。")] * 12
        app._select_ai_render_reply(win, state, huge)
        app.update_idletasks()
        sh = win.winfo_screenheight()
        self.assertLessEqual(win.winfo_height(), int(sh * 0.88) + 4)  # 超高时封顶
        self.assertTrue(win._sel_scroll.winfo_ismapped())  # 并出滚动条
        win.destroy()

    def test_copy_card_cjk_translation_height(self):
        app = self.app
        app._show_copy_trans_card("Given the rapid development of technology, how do you think a child can survive?", 60, 60)
        app.update_idletasks()
        long_zh = "考虑到科技的快速发展，你认为一个没有知识的孩子在社会中如何生存这是一个需要认真思考的问题因为知识是立足之本"
        app._copy_trans_fill(long_zh)
        app.update_idletasks()
        dc = app._ct_tran.count("1.0", "end", "displaylines")
        n = dc[0] if isinstance(dc, tuple) else dc
        self.assertGreaterEqual(int(n), 3)  # wrap=char 后中文能真折行 (word 时只有 1 行溢出)
        self.assertEqual(int(app._ct_tran.cget("height")), min(10, int(n)))
        app._close_copy_trans()

    def test_mini_trans_ai_reply_renders(self):
        app = self.app
        app._build_mini_translate()
        app.update_idletasks()
        texts = []
        def walk(w):
            try: texts.append(str(w.cget("text")))
            except Exception: pass
            for k in w.winfo_children(): walk(k)
        walk(app._mini_trans_win)
        self.assertIn("AI 智能回复", texts)
        app._mt_in.insert("1.0", "Given the rapid development of technology, how do you think?")
        app._ai_ready = lambda route: True
        app._ai_chat_messages = lambda msgs, **kw: "Kids can learn by observing others.\nPlay builds real skills.\nCuriosity keeps them learning."
        app._reply_pairs = lambda cands, tgt: [(c, "译:" + c) for c in cands]
        app._mt_ai_reply()
        self.assertTrue(self._pump_until(lambda: len(app._mt_reply_box.winfo_children()) >= 3))
        app.update_idletasks()
        kids = app._mt_reply_box.winfo_children()
        self.assertGreaterEqual(len(kids), 3)  # 3 条候选行 + 换一批行
        app._mini_trans_win.destroy()


if __name__ == "__main__":
    unittest.main()
