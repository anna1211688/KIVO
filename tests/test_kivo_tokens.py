"""kivo.tokens 设计令牌测试。

验证：
1. 浅/深配色键集合一致、颜色值合法；
2. 间距/圆角/字号/动效等结构令牌完整；
3. （关键）tokens 与 main.py 中 App 类现有 UI_* 属性、THEME_DARK 逐字一致，
   保证集中令牌是现有外观的精确镜像，接入时零视觉变化。
"""
import ast
import pathlib
import unittest

from kivo import tokens

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _app_ui_attributes():
    """从 App 类体提取 UI_* 字符串类属性。"""
    out = {}
    for node in APP.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.startswith("UI_"):
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        out[target.id] = node.value.value
    return out


def _app_theme_dark():
    """从 App 类体提取 THEME_DARK 字典常量。"""
    for node in APP.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "THEME_DARK" for t in node.targets
        ):
            dic = node.value
            return {k.value: v.value for k, v in zip(dic.keys, dic.values)}
    raise AssertionError("未找到 App.THEME_DARK")


class TokenStructureTests(unittest.TestCase):
    def test_light_dark_same_keys(self):
        self.assertEqual(set(tokens.LIGHT), set(tokens.DARK))

    def test_all_colors_are_hex(self):
        for scheme in ("light", "dark"):
            for name, value in tokens.colors(scheme).items():
                self.assertTrue(tokens.is_hex_color(value), f"{scheme}.{name}={value} 不是合法 hex")

    def test_spacing_radius_font_duration(self):
        self.assertEqual(tokens.SPACING, {"sp1": 4, "sp2": 8, "sp3": 12, "sp4": 16, "sp5": 24, "sp6": 32})
        self.assertEqual(tokens.RADIUS, {"card": 16, "btn": 10, "input": 10, "pill": 999})
        self.assertEqual(tokens.FONT_SIZE, {"brand": 20, "page": 18, "card": 12, "body": 10, "caption": 9, "micro": 8})
        self.assertEqual(tokens.DURATION, {"fast": 120, "base": 180})
        self.assertEqual(tokens.ROW_HEIGHT, 44)

    def test_get_and_unknown_scheme(self):
        self.assertEqual(tokens.get("UI_ACCENT", "light"), "#007AFF")
        with self.assertRaises(KeyError):
            tokens.get("NOT_EXIST")
        with self.assertRaises(ValueError):
            tokens.colors("rainbow")

    def test_font_family(self):
        self.assertEqual(tokens.font_family("win32"), "Microsoft YaHei UI")
        self.assertEqual(tokens.font_family("linux"), "Noto Sans CJK SC")


class TokenMirrorConsistencyTests(unittest.TestCase):
    def test_light_matches_app_ui_attributes(self):
        attrs = _app_ui_attributes()
        # App 中每个 UI_* 属性都应在 tokens.LIGHT 且逐字一致
        self.assertEqual(set(attrs), set(tokens.LIGHT))
        for name, value in attrs.items():
            self.assertEqual(tokens.LIGHT[name], value, f"浅色令牌 {name} 与 main.py 不一致")

    def test_dark_matches_app_theme_dark(self):
        dark = _app_theme_dark()
        self.assertEqual(set(dark), set(tokens.DARK))
        for name, value in dark.items():
            self.assertEqual(tokens.DARK[name], value, f"深色令牌 {name} 与 main.py 不一致")


if __name__ == "__main__":
    unittest.main()
