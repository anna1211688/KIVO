# -*- coding: utf-8 -*-
"""v1.7.29 守卫: 全面整改 — 硬编码 UI 色收编令牌、裸字体清除、新 masters 在位。

- #C44536 (日历周末红) 与 #64748B (AI 动作图标默认灰) 全文件禁回归;
- 日历段落改用 UI_DANGER; _draw_* 默认色走 color or self.UI_MUTED;
- 图库文件名标签用 _ui_font(8), 不再有 font=("", 8);
- _LUCIDE_B64 含 arrow-up / arrow-down / plus 三个新 master。
用短断言, 避免失败时倾倒整个源码。
"""
import io
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = io.open(os.path.join(HERE, "..", "main.py"), encoding="utf-8").read()


def _seg(start, end):
    i = SRC.index(start)
    return SRC[i:SRC.index(end, i)]


class TestTokenizedColors(unittest.TestCase):
    def test_no_hardcoded_gap_colors(self):
        for hexv in ("#C44536", "#64748B"):
            self.assertTrue(hexv not in SRC, f"hardcoded {hexv}")

    def test_calendar_uses_danger(self):
        seg = _seg("foreground=self.UI_DANGER if di >= 5", "def open_world_clock")
        self.assertTrue("UI_DANGER" in seg)

    def test_draw_defaults_use_muted(self):
        self.assertGreaterEqual(SRC.count("color or self.UI_MUTED"), 7)
        self.assertTrue('color="#64748B"' not in SRC, "draw default hex")


class TestFontsAndMasters(unittest.TestCase):
    def test_no_bare_font(self):
        self.assertTrue('font=("", 8)' not in SRC, "bare font tuple")
        self.assertTrue("font=self._ui_font(8)" in SRC)

    def test_new_masters(self):
        for name in ("arrow-up", "arrow-down", "plus"):
            self.assertTrue(f'"{name}":' in SRC, f"master missing: {name}")
            self.assertTrue(f'_lucide_photo("{name}"' in SRC, f"site missing: {name}")


if __name__ == "__main__":
    unittest.main()
