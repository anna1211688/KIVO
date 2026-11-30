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


class SaveKeepsKeyTests(unittest.TestCase):
    """v1.7.10 加固: 模型中心保存时密钥框留空不得覆盖已存 Key (用户报谷歌 Key 丢失)。"""
    def _app(self, ai_items):
        import configparser
        app = M.App.__new__(M.App)
        cfg = configparser.RawConfigParser()
        cfg.optionxform = str
        cfg.add_section("AI")
        for k, v in ai_items.items(): cfg.set("AI", k, v)
        app.cfg = cfg
        app.save_config = lambda: True
        return app

    def test_blank_field_keeps_saved_key(self):
        app = self._app({"Service": "gemini", "GeminiKey": "sk-old", "GeminiModel": "gemini-2.0-flash"})
        store = {"gemini": ["", "gemini-3.8-flash", ""], "zhipu": ["sk-z", "glm-4", ""]}
        app._save_ai_settings("gemini", store)
        self.assertEqual(app.cfg.get("AI", "GeminiKey"), "sk-old")   # 没被空值覆盖
        self.assertEqual(app.cfg.get("AI", "ApiKey"), "sk-old")      # 镜像也用保住的 Key
        self.assertEqual(app.cfg.get("AI", "GeminiModel"), "gemini-3.8-flash")  # 模型照常更新
        self.assertEqual(app.cfg.get("AI", "ZhipuKey"), "sk-z")

    def test_new_key_still_saves(self):
        app = self._app({"Service": "gemini", "GeminiKey": "sk-old"})
        app._save_ai_settings("gemini", {"gemini": ["sk-new", "m", ""]})
        self.assertEqual(app.cfg.get("AI", "GeminiKey"), "sk-new")

    def test_blank_falls_back_to_legacy_mirror(self):
        app = self._app({"Service": "gemini", "ApiKey": "sk-legacy"})
        app._save_ai_settings("gemini", {"gemini": ["", "m", ""]})
        self.assertEqual(app.cfg.get("AI", "GeminiKey"), "sk-legacy")

    def test_explicit_clear_still_works(self):
        # 点了「清除密钥」的服务商故意存空 (清掉历史串写进去的假 Key), 不受留空加固影响
        app = self._app({"Service": "gemini", "GeminiKey": "sk-junk", "ApiKey": "sk-junk"})
        app._save_ai_settings("gemini", {"gemini": ["", "m", ""]}, clear_keys={"gemini"})
        self.assertEqual(app.cfg.get("AI", "GeminiKey"), "")
        self.assertEqual(app.cfg.get("AI", "ApiKey"), "")


class ChatModelSyncTests(unittest.TestCase):
    """顶栏模型下拉同步 (用户真机反馈: 设置里加了模型, AI 助手下拉不显示):
    refresh_chat_models 须挂到 self, 且 _show_ai_panel 每次打开都调用它。"""

    @classmethod
    def setUpClass(cls):
        import ast
        cls.ast = ast
        cls.tree = ast.parse(SRC)

    def _func_src(self, name):
        for node in self.ast.walk(self.tree):
            if isinstance(node, self.ast.FunctionDef) and node.name == name:
                return self.ast.get_source_segment(SRC, node) or ""
        self.fail("missing " + name)

    def test_refresh_stored_on_self(self):
        self.assertIn("self._refresh_chat_models = refresh_chat_models", self._func_src("_build_ai_panel"))

    def test_show_panel_refreshes_models(self):
        body = self._func_src("_show_ai_panel")
        self.assertIn("_refresh_chat_models", body)
        self.assertIn("_rcm()", body)


if __name__ == "__main__":
    unittest.main()
