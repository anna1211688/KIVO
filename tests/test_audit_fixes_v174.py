# -*- coding: utf-8 -*-
"""2026-11-29 全代码审查修复的回归守卫 (4 项低危):
1) 更新版号守卫 re.match→fullmatch  2) 小红书域名整域/子域匹配
3) 备份导入 zip 条目流式限读 (防解压炸弹)  4) 安全算术限长。"""
import ast, io, pathlib, unittest, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
APP_METHODS = {n.name: n for n in APP.body if isinstance(n, ast.FunctionDef)}

def load_module_function(name, ns=None):
    node = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {} if ns is None else ns
    exec(ast.get_source_segment(SOURCE, node), ns)
    return ns[name]

is_xhs = load_module_function("_dl_is_xhs_url")
import re as _re
_ns = {"re": _re}
exec(ast.get_source_segment(SOURCE, APP_METHODS["_safe_eval_math"]), _ns)
safe_eval = _ns["_safe_eval_math"]

class TagGuardTests(unittest.TestCase):
    def test_fetch_uses_fullmatch(self):
        body = ast.get_source_segment(SOURCE, APP_METHODS["_fetch_latest_release"])
        self.assertIn('re.fullmatch(r"v?\\d+\\.\\d+\\.\\d+", tag)', body)

class XhsHostTests(unittest.TestCase):
    def test_exact_and_subdomain_match(self):
        self.assertTrue(is_xhs("https://xiaohongshu.com/explore/1"))
        self.assertTrue(is_xhs("https://www.xiaohongshu.com/explore/1"))
        self.assertTrue(is_xhs("https://xhslink.cn/aBc"))
    def test_lookalike_hosts_rejected(self):
        self.assertFalse(is_xhs("https://fake-xiaohongshu.com/explore/1"))
        self.assertFalse(is_xhs("https://xiaohongshu.com.evil.com/explore/1"))
        self.assertFalse(is_xhs("https://notxhslink.cn/aBc"))
        self.assertFalse(is_xhs("https://example.com/"))

class ZipCappedTests(unittest.TestCase):
    """标记文件读入改为限量读 (旧版 z.read(marker) 无任何上限); 条目读入同样流式限读。"""
    def test_marker_and_entries_use_capped_read(self):
        body = ast.get_source_segment(SOURCE, APP_METHODS["_import_backup"])
        self.assertIn("fh.read(limit + 1)", body)
        self.assertIn("_read_capped(z, marker", body)
        self.assertIn("_read_capped(z, name, limit)", body)
        self.assertNotIn("z.read(", body.replace("_read_capped(z, marker", "").replace("_read_capped(z, name", ""))

    def test_oversized_marker_rejected(self):
        import json, os, tempfile, time, types
        with tempfile.TemporaryDirectory() as td:
            zp = os.path.join(td, "in.zip")
            with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("kivo_backup.json", b" " * (2 * 1024 * 1024))  # 2MB > 标记 1MB 上限
            ns = {"json": json, "os": os, "re": _re, "time": time, "BASE": td, "VERSION": "1.7.4"}
            _ns2 = dict(ns)
            exec(ast.get_source_segment(SOURCE, APP_METHODS["_import_backup"]), _ns2)
            fake = types.SimpleNamespace(_BACKUP_FILES=[])
            with self.assertRaises(ValueError):
                _ns2["_import_backup"](fake, zp)

class SafeEvalTests(unittest.TestCase):
    def test_normal_math_still_works(self):
        self.assertEqual(safe_eval("1+2*3"), 7)
        self.assertEqual(safe_eval("(1+2)/4"), 0.75)
    def test_overlong_rejected(self):
        self.assertIsNone(safe_eval("1*" * 150 + "1"))
    def test_pow_still_rejected(self):
        self.assertIsNone(safe_eval("2**10"))

if __name__ == "__main__":
    unittest.main()
