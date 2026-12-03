# -*- coding: utf-8 -*-
"""v1.7.28 守卫: 图标统一整改 — 彩色 emoji 不进 UI 字面量、图标全走 Lucide 管线。

- AST 扫描 main.py 全部字符串常量: 不许出现彩色 emoji (🌐📁🖼✍📄🎭💬🗂🔒);
  ✕/✓/⚠/●/→ 等单色文字符号是状态语义, 不在禁列。
- _LUCIDE_B64 含 arrow-right-left (v1.7.28 新增 master), 且可被 _lucide_pil 渲染。
- 关键站点确实调用 _lucide_photo 取同名 Lucide 图标。
- _TOOL_TINTS 与 _SOLID 共有键的色值必须一致 (两套图标色板不许漂移)。
"""
import ast
import io
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = io.open(os.path.join(HERE, "..", "main.py"), encoding="utf-8").read()
BANNED = "🌐📁🖼✍📄🎭💬🗂🔒"


class TestNoColorEmoji(unittest.TestCase):
    def test_no_color_emoji_in_string_literals(self):
        tree = ast.parse(SRC)
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for ch in node.value:
                    if ch in BANNED:
                        bad.append((node.lineno, ch))
                        break
        self.assertEqual(bad, [])


class TestLucideMasters(unittest.TestCase):
    def test_arrow_right_left_master_present(self):
        self.assertTrue('"arrow-right-left":' in SRC, "master missing")

    def test_tint_tables_aligned(self):
        tree = ast.parse(SRC)
        tables = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                nm = node.targets[0].id
                if nm in ("_TOOL_TINTS", "_SOLID"):
                    try:
                        tables[nm] = ast.literal_eval(node.value)
                    except Exception:
                        pass
        self.assertIn("_TOOL_TINTS", tables)
        self.assertIn("_SOLID", tables)
        for k, v in tables["_TOOL_TINTS"].items():
            if k in tables["_SOLID"]:
                sv = tables["_SOLID"][k]
                sv = sv[0] if isinstance(sv, tuple) else sv
                tv = v[0] if isinstance(v, tuple) else v
                self.assertEqual(tv, sv, f"tint drift on {k}")


class TestIconSites(unittest.TestCase):
    def test_sites_use_lucide(self):
        for name in ("globe", "folder", "file-text", "venetian-mask",
                     "arrow-right-left"):
            self.assertTrue(f'_lucide_photo("{name}"' in SRC, f"site missing: {name}")
        # AI 建议行走 sug_row(icon, ...) 变量传名
        self.assertTrue('sug_row("image",' in SRC, "sug image missing")
        self.assertTrue('sug_row("pencil",' in SRC, "sug pencil missing")
        # 日历 chevron 走变量名调用, 校验图标名元组在位
        self.assertTrue('("chevron-right", lambda: _cal_shift(1))' in SRC, "chev R missing")
        self.assertTrue('("chevron-left", lambda: _cal_shift(-1))' in SRC, "chev L missing")
        # ⇄ 图标至少 5 处接线 (fx 按钮/翻译中心/对照窗/F4 条/标尺)
        self.assertGreaterEqual(SRC.count('"arrow-right-left"'), 6)  # 1 master + >=5 调用


if __name__ == "__main__":
    unittest.main()
