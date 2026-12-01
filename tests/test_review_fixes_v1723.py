# -*- coding: utf-8 -*-
"""v1.7.23 审查整改守卫: P0 未定义属性 (AST 全量扫描) / 设置页故障隔离 / 结果框恢复可编辑 / 全面板构建冒烟。"""
import ast
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PATH = os.path.join(ROOT, "main.py")
SOURCE = open(SRC_PATH, encoding="utf-8").read()


def _load_mod():
    spec = importlib.util.spec_from_file_location("kivo_main_v1723", SRC_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestNoUndefinedAttrs(unittest.TestCase):
    """P0 根因守卫: main.py 里所有 self.* 读取必须有定义 (赋值/方法/类属性/Tk 继承/setattr 字面量)。"""

    def test_no_undefined_self_attrs(self):
        mod = _load_mod()
        tree = ast.parse(SOURCE)
        assigned = set()
        for _v in vars(mod).values():  # 模块内所有类的继承成员 (含 tk.Canvas 子类如圆角画布控件)
            if isinstance(_v, type): assigned |= set(dir(_v))
        loads = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assigned.add(node.name)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
                if isinstance(node.ctx, ast.Store):
                    assigned.add(node.attr)
                elif isinstance(node.ctx, ast.Load):
                    loads.add(node.attr)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "setattr":
                if len(node.args) >= 2 and isinstance(node.args[0], ast.Name) and node.args[0].id == "self" \
                        and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    assigned.add(node.args[1].value)
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, ast.Assign):
                        for t in item.targets:
                            for n in ast.walk(t):
                                if isinstance(n, ast.Name):
                                    assigned.add(n.id)
        missing = sorted(loads - assigned)
        self.assertEqual(missing, [], "未定义的 self.* 引用: %s" % missing)

    def test_asr_models_defined(self):
        mod = _load_mod()
        self.assertEqual(mod.App._VOICE_ASR_MODELS.get("zhipu"), "glm-asr-2512")
        self.assertEqual(mod.App._VOICE_ASR_MODELS.get("openai"), "whisper-1")
        self.assertIn("siliconflow", mod.App._VOICE_ASR_MODELS)


class TestFixWiring(unittest.TestCase):
    def _seg(self, name):
        tree = ast.parse(SOURCE)
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.get_source_segment(SOURCE, fn)

    def test_settings_form_isolated(self):
        seg = self._seg("_build_settings_panel")
        self.assertIn('_log_crash("build-ai-form"', seg)

    def test_editable_boxes_restored(self):
        for fn in ("_show_ai_translate", "_show_translate_bar", "show_text_result"):
            self.assertNotIn("_make_readonly_text", self._seg(fn), fn)

    def test_sel_ans_width_guard(self):
        # v1.7.25: 宽度兜底随统一定尺寸逻辑搬进 _sel_fit (划词窗内容区改可滚动 + 按内容定尺寸)
        self.assertIn("winfo_reqwidth", self._seg("_sel_fit"))


@unittest.skipUnless(os.environ.get("DISPLAY"), "需要显示环境 (Xvfb) 才跑真构建冒烟")
class TestPanelSmoke(unittest.TestCase):
    def test_all_panels_build(self):
        import glob
        import tkinter as tk
        import traceback
        cfg_path = os.path.join(ROOT, "Config.ini")
        cfg_bak = open(cfg_path, "rb").read() if os.path.exists(cfg_path) else None
        before = set(glob.glob(os.path.join(ROOT, "ai_*.json*"))) | set(glob.glob(os.path.join(ROOT, "ai_chat_images", "*")))
        mod = _load_mod()
        app = None
        try:
            errs = []
            app = mod.App()
            app.report_callback_exception = lambda e, v, tb: errs.append("".join(traceback.format_exception(e, v, tb)))
            for name in ("_show_main_view", "_show_ai_panel", "_show_texttrans_panel", "_show_voice_panel",
                         "_show_phrases_panel", "_show_fx_panel", "open_calc", "_show_clock_panel",
                         "_show_dl_panel", "_show_gallery_panel", "_show_dev_panel", "_show_pomo_panel",
                         "_show_winman_panel", "_show_batch_panel", "_show_settings_panel", "_show_selfcheck_panel"):
                getattr(app, name)()
                app.update_idletasks(); app.update()
            top = tk.Toplevel(app); top.withdraw()
            app._build_ai_form(top)
            app.update_idletasks(); app.update()
            self.assertEqual(errs, [])
        finally:
            try:
                if app is not None: app.destroy()
            except Exception: pass
            if cfg_bak is not None:
                open(cfg_path, "wb").write(cfg_bak)
            after = set(glob.glob(os.path.join(ROOT, "ai_*.json*"))) | set(glob.glob(os.path.join(ROOT, "ai_chat_images", "*")))
            for f in after - before:
                try: os.remove(f)
                except Exception: pass


if __name__ == "__main__":
    unittest.main()
