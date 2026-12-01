# -*- coding: utf-8 -*-
"""v1.7.26 全量审查守卫:
1) pyflakes 未定义名扫描 (orig_txt NameError 正是这类: 名字只在兄弟嵌套函数里定义, 构建冒烟点不到);
2) Xvfb 行为: 截图翻译对照窗的「AI 智能回复」按钮点了必须真调到 _result_ai_reply 且 text 是 OCR 原文。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestNoUndefinedNames(unittest.TestCase):
    def test_main_py_has_no_undefined_names(self):
        try:
            from pyflakes.api import checkPath
            from pyflakes.reporter import Reporter
        except Exception:
            self.skipTest("pyflakes 未安装 (本地审查环境装有; CI 跳过)")
        import io as _io
        out, err = _io.StringIO(), _io.StringIO()
        checkPath(os.path.join(ROOT, "main.py"), Reporter(out, err))
        msgs = [l for l in (out.getvalue() + err.getvalue()).splitlines() if "undefined name" in l]
        self.assertEqual(msgs, [])


@unittest.skipUnless(os.environ.get("DISPLAY"), "需要显示环境 (Xvfb)")
class TestCompareAiButton(unittest.TestCase):
    def test_compare_window_ai_button_passes_ocr_text(self):
        import glob
        import tkinter as tk
        import traceback
        cfg_path = os.path.join(ROOT, "Config.ini")
        cfg_bak = open(cfg_path, "rb").read() if os.path.exists(cfg_path) else None
        before = set(glob.glob(os.path.join(ROOT, "ai_*.json*")))
        import main
        app = None
        try:
            errs = []
            app = main.App()
            app.report_callback_exception = lambda e, v, tb: errs.append("".join(traceback.format_exception(e, v, tb)))
            from PIL import Image
            img = Image.new("RGB", (200, 80), (255, 255, 255))
            lines = [{"t": "Hello world", "x": 0, "y": 0, "w": 100, "h": 20},
                     {"t": "Second line", "x": 0, "y": 30, "w": 100, "h": 20}]
            app.show_translate_compare(img, lines, "zh-CN", ["你好世界", "第二行"], anchor=(10, 10, 210, 90))
            app.update_idletasks(); app.update()
            got = {}
            app._result_ai_reply = lambda *a, **kw: got.update(kw)
            target = None
            def walk(w):
                nonlocal target
                try:
                    if isinstance(w, tk.ttk.Button) and "智能回复" in str(w.cget("text")): target = w
                except Exception: pass
                for k in w.winfo_children(): walk(k)
            for w in app.winfo_children(): walk(w)
            self.assertIsNotNone(target)
            target.invoke()
            app.update_idletasks(); app.update()
            self.assertEqual(errs, [])
            self.assertEqual(got.get("text"), "Hello world\nSecond line")
        finally:
            try:
                if app is not None: app.destroy()
            except Exception: pass
            if cfg_bak is not None: open(cfg_path, "wb").write(cfg_bak)
            after = set(glob.glob(os.path.join(ROOT, "ai_*.json*")))
            for f in after - before:
                try: os.remove(f)
                except Exception: pass


if __name__ == "__main__":
    unittest.main()
