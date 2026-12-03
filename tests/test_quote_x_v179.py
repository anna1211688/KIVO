"""v1.7.9 回归守卫: 追问引用条的 ✕ 关闭按钮在条右端、够大够显眼 (用户指图要求)。

原先 ✕ 在摘要第一行的行尾 (10pt 浅灰), 用户在照片里指着引用条右端说
「这里应该设置一个×关闭按钮」— 等于没找到。改: ✕ 挂到 quote_bar 本级
右侧垂直居中, 12pt 深色, 悬停变蓝, 点击仍是 clear_quote。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
SEG = ast.get_source_segment(SOURCE, next(
    n for n in APP.body if isinstance(n, ast.FunctionDef) and n.name == "_build_ai_panel"))


class QuoteXTests(unittest.TestCase):
    def test_x_on_bar_right_side(self):
        # v1.7.31: 文字 ✕ 换 Lucide 图 (helper 统一), v1.7.9 的要求不变: 条右端 + 大尺寸醒目
        self.assertIn('quote_x = self._make_x_label(quote_bar', SEG)
        self.assertIn("size=15", SEG)
        self.assertIn('quote_x.pack(side="right"', SEG)
        self.assertNotIn("quote_x = tk.Label(qrow1", SEG)

    def test_x_still_clears_quote(self):
        self.assertIn('quote_x.bind("<Button-1>", lambda e: clear_quote())', SEG)


if __name__ == "__main__":
    unittest.main()
