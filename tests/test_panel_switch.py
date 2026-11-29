"""Regression guards for main-window view switching (panel stacking bug).

v1.7.1 真机 bug: 边栏切换页面时旧页面没被收走, 几个页面叠在一起显示。
根源是五个 _show_* 入口各自维护的隐藏清单漏了后加的面板 (项目/语音等),
切到 AI 助手/剪贴板/汇率时项目面板赖着不走, 越切叠得越多。
v1.7.2 起统一走 App._forget_main_panels + App._MAIN_PANELS 全集清单;
本文件用 AST 静态检查守住不变量, 不启动 Tk 即可跑:
1. 每个 _show_* 视图入口都必须调用 _forget_main_panels;
2. 所有 _build_* 里建的主面板都必须在 _MAIN_PANELS 里 (辅助面板归
   _forget_aux_panels、文本翻译面板归 _texttrans_on_hide, 除外)。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
METHODS = {n.name: n for n in APP.body if isinstance(n, ast.FunctionDef)}

AUX_PANELS = {"_settings_panel", "_selfcheck_panel", "_gallery_panel", "_clockset_panel"}
TT_PANEL = "_tt_panel"


def _main_panels():
    for node in APP.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "_MAIN_PANELS" for t in node.targets):
            return {e.value for e in node.value.elts if isinstance(e, ast.Constant)}
    raise AssertionError("_MAIN_PANELS not found on App")


def _built_panels():
    out = set()
    for name, fn in METHODS.items():
        if not name.startswith("_build_"):
            continue
        for node in ast.walk(fn):
            if (isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)
                    and node.attr.endswith("_panel")
                    and isinstance(node.value, ast.Name) and node.value.id == "self"):
                out.add(node.attr)
    return out


def _calls(fn, attr_name):
    return any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr == attr_name
        for node in ast.walk(fn))


class PanelSwitchTest(unittest.TestCase):
    def test_every_show_entry_forgets_main_panels(self):
        entries = [n for n in METHODS
                   if n == "_show_main_view"
                   or (n.startswith("_show_") and n.endswith("_panel"))]
        self.assertGreaterEqual(len(entries), 15)  # 入口清单本身别被误删
        for name in entries:
            with self.subTest(entry=name):
                self.assertTrue(
                    _calls(METHODS[name], "_forget_main_panels"),
                    f"{name} 未调用 _forget_main_panels, 切走时旧面板会叠屏")

    def test_main_panels_cover_all_built_panels(self):
        built = _built_panels() - AUX_PANELS - {TT_PANEL}
        missing = built - _main_panels()
        self.assertEqual(
            missing, set(),
            f"这些主面板不在 _MAIN_PANELS 里, 切换时藏不掉: {sorted(missing)}")

    def test_forget_aux_covers_aux_panels(self):
        fn = METHODS["_forget_aux_panels"]
        listed = {n.value for n in ast.walk(fn)
                  if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        self.assertTrue(AUX_PANELS <= listed)


if __name__ == "__main__":
    unittest.main()
