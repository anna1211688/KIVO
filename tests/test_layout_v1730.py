# -*- coding: utf-8 -*-
"""v1.7.30 守卫: AI 面板自适应宽度。

- 源码: 模型下拉最小宽度 16, 且以 fill/expand 在右侧链接之后 pack。
- 行为 (DISPLAY 门控): 默认窗口尺寸 (1920x1080 下约 960x720) 打开 AI 面板,
  发送按钮画布必须完整落在窗口内 (整改前会被裁掉约一半)。
"""
import io
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = io.open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()


class TestComboPackSource(unittest.TestCase):
    def test_combo_deferred_expand_pack(self):
        self.assertTrue('chat_model_box.pack(side="left", fill="x", expand=True, padx=(8, 4))' in SRC,
                        "deferred expand pack missing")
        self.assertTrue('width=16, state="readonly"' in SRC, "combo min width not 16")
        self.assertTrue('chat_model_box.pack(side="left", padx=(8, 4))' not in SRC.replace(
            'chat_model_box.pack(side="left", fill="x", expand=True, padx=(8, 4))', ""), "old pack still present")


@unittest.skipUnless(os.environ.get("DISPLAY"), "needs a display (Xvfb in CI/dev)")
class TestAiPanelFitsWindow(unittest.TestCase):
    def test_send_button_inside_window(self):
        import glob
        import tkinter as tk
        cfg_path = os.path.join(ROOT, "Config.ini")
        cfg_bak = open(cfg_path, "rb").read() if os.path.exists(cfg_path) else None
        before = set(glob.glob(os.path.join(ROOT, "ai_*.json*")))
        import main
        app = None
        try:
            app = main.App()
            app.deiconify()
            for _ in range(30):
                app.update_idletasks(); app.update()
            app._show_ai_panel()
            for _ in range(10):
                app.update_idletasks(); app.update()
            win_r = app.winfo_rootx() + app.winfo_width()
            # 发送画布: AI 面板内 80x42 的 Canvas
            found = []

            def walk(w):
                if isinstance(w, tk.Canvas):
                    try:
                        if w.winfo_width() == 80 and w.winfo_height() == 42:
                            found.append(w)
                    except Exception:
                        pass
                for k in w.winfo_children():
                    walk(k)

            walk(app._ai_panel)
            self.assertTrue(found, "send canvas not found")
            cv = found[0]
            self.assertLessEqual(cv.winfo_rootx() + cv.winfo_width(), win_r + 1,
                                 "send button clipped outside window")
        finally:
            if app is not None:
                try:
                    app.destroy()
                except Exception:
                    pass
            if cfg_bak is not None:
                open(cfg_path, "wb").write(cfg_bak)
            for f in set(glob.glob(os.path.join(ROOT, "ai_*.json*"))) - before:
                try:
                    os.remove(f)
                except Exception:
                    pass


if __name__ == "__main__":
    unittest.main()
