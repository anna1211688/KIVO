# -*- coding: utf-8 -*-
"""v1.7.31 守卫: 关闭叉统一 Lucide 化。

- App._make_x_label 存在, 且全文件 text="✕" 只剩 helper 的图标失败兜底一处;
- 9 个站点都改走 helper (或截图工具栏的图片按钮路径);
- 关键点击行为字符串保持不变 (迷你窗 withdraw / 划词窗 destroy / 引用条 clear_quote)。
用短断言, 避免失败时倾倒整个源码。
"""
import io
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = io.open(os.path.join(HERE, "..", "main.py"), encoding="utf-8").read()


class TestXLabels(unittest.TestCase):
    def test_helper_and_single_fallback(self):
        self.assertTrue("def _make_x_label(self, parent, bg" in SRC, "helper missing")
        self.assertEqual(SRC.count('text="✕"'), 1, "text ✕ remains outside helper fallback")

    def test_sites_converted(self):
        self.assertGreaterEqual(SRC.count("_make_x_label("), 9)  # def + >=8 调用
        for frag in ('xl = self._make_x_label(head, self.UI_HEAD_BG',
                     'xl = self._make_x_label(hd, self.UI_SURFACE',
                     'x = self._make_x_label(row, SIDE_BG',
                     'attach_x = self._make_x_label(attach_bar',
                     'quote_x = self._make_x_label(quote_bar',
                     '_sel_x = self._make_x_label(_sel_head',
                     '_prompt_x_lbl = self._make_x_label(ind_row',
                     '_fx = self._make_x_label(strip'):
            self.assertTrue(frag in SRC, f"site missing: {frag[:40]}")

    def test_behaviors_kept(self):
        for frag in ('xl.bind("<Button-1>", lambda e: win.withdraw())',
                     '_sel_x.bind("<Button-1>", lambda e: win.destroy())',
                     'quote_x.bind("<Button-1>", lambda e: clear_quote())',
                     'attach_x.bind("<Button-1>", lambda e: clear_attach())'):
            self.assertTrue(frag in SRC, f"behavior changed: {frag[:40]}")


if __name__ == "__main__":
    unittest.main()
