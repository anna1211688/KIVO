"""v1.7.3 回归守卫: F4 截图翻译浮动条译文框高度必须按真实折行校准。

真机 bug: 浮动条译文框高度靠字符宽度估行数 × 固定 24px 行高, 中文字体
度量偏差让框矮了几像素, 最后一行被底边切掉 (「早上好」只剩上半截)。
v1.7.1 只修了完整结果窗, 浮动条漏网。v1.7.3 起浮动条在 place() 里调
_fit_tran_height: 行数取文本框真实 displaylines (注意个别 Python 版本
count 返回单元素元组, 必须两种都接), 高度按文本框真实请求高反推。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
BAR = next(n for n in APP.body if isinstance(n, ast.FunctionDef) and n.name == "_show_translate_bar")
BAR_SRC = ast.get_source_segment(SOURCE, BAR)


class F4BarHeightTest(unittest.TestCase):
    def test_fit_uses_real_displaylines(self):
        self.assertIn("_fit_tran_height", BAR_SRC)
        self.assertIn('"displaylines"', BAR_SRC)
        self.assertIn("winfo_reqheight", BAR_SRC)  # 高度按文本框真实请求高反推, 不再固定 24px/行

    def test_count_tuple_shape_guarded(self):
        # count() 在个别 Python 版本返回 (n,) 元组, 直接 int() 会抛错让校准静默失效
        self.assertIn("isinstance(c, tuple)", BAR_SRC)

    def test_place_refits_height(self):
        place = next(n for n in ast.walk(BAR)
                     if isinstance(n, ast.FunctionDef) and n.name == "place")
        self.assertIn("_fit_tran_height()", ast.get_source_segment(SOURCE, place))

    def test_retranslate_no_longer_uses_estimate(self):
        self.assertNotIn("_tran_lines(new_txt) * 24", BAR_SRC)


if __name__ == "__main__":
    unittest.main()
