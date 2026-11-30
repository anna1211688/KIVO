"""Guard cookie-file size and atomic replacement to protect login state."""
import ast
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
APP=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="App")
METHOD=next(n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name=="_build_dl_panel")
TEXT=ast.get_source_segment(SOURCE,METHOD)
class CookieFileSafetyTests(unittest.TestCase):
    def test_cookie_file_reads_are_bounded(self):
        self.assertIn("COOKIE_MAX_BYTES = 10 * 1024 * 1024",TEXT)
        self.assertIn("raw = f.read(COOKIE_MAX_BYTES + 1)",TEXT)
        self.assertIn("raw_new = f.read(COOKIE_MAX_BYTES + 1)",TEXT)
        self.assertIn("raw_old = f.read(COOKIE_MAX_BYTES + 1)",TEXT)
    def test_oversize_merge_preserves_existing_file(self):
        self.assertIn("现有 cookies.txt 超过 10 MiB, 为保护原登录数据已停止覆盖",TEXT)
        self.assertIn("合并后的 cookies.txt 超过 10 MiB, 原登录数据未更改",TEXT)
        self.assertIn("_atomic_write(p, merged)",TEXT)
        self.assertNotIn('open(p, "w", encoding="utf-8", newline="\\n")',TEXT)
if __name__=="__main__": unittest.main()
