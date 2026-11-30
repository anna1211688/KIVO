"""v1.7.12: 直连下载原子写入的行为级测试 (AST 抽出 dl_fetch_file 本体, 假响应驱动)。
守的四件事: 成功才落目标文件; 中途失败不损坏已有同名文件; Content-Length 对不上拒绝落盘; 临时文件不残留。"""
import ast
import os
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
NODE = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == "dl_fetch_file")


class _FakeBar:
    def configure(self, **kw): pass


class _FakeVar:
    def set(self, v): pass


class _FakeSelf:
    def __init__(self): self.puts = []
    class _Q:
        def __init__(self, outer): self.outer = outer
        def put(self, item): self.outer.puts.append(item)
    @property
    def _ui_queue(self): return _FakeSelf._Q(self)
    def t(self, key, fallback=""): return fallback


class _FakeResp:
    def __init__(self, chunks, headers=None, fail_at=None):
        self._chunks = list(chunks)
        self.headers = headers or {}
        self._fail_at = fail_at
        self._reads = 0
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, n):
        self._reads += 1
        if self._fail_at is not None and self._reads == self._fail_at:
            raise ConnectionError("boom mid-stream")
        if self._chunks: return self._chunks.pop(0)
        return b""


class DlAtomicBehaviorTests(unittest.TestCase):
    def _fetch(self, resp):
        holder = {"resp": resp}
        ns = {"os": os, "_DL_XHS_UA": "UA-TEST",
              "_open_url_loose": lambda req, timeout=None: holder["resp"],
              "self": _FakeSelf(), "bar": _FakeBar(), "st_var": _FakeVar()}
        exec(compile(ast.Module(body=[NODE], type_ignores=[]), "main.py", "exec"), ns)
        return ns["dl_fetch_file"]

    def test_success_writes_content_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.jpg")
            fetch = self._fetch(_FakeResp([b"hello ", b"world"], {"Content-Length": "11"}))
            fetch("https://x.test/a.jpg", path, 0, 1)
            self.assertEqual(open(path, "rb").read(), b"hello world")
            self.assertEqual([f for f in os.listdir(d) if f.endswith(".part")], [])

    def test_mid_stream_failure_keeps_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.jpg")
            with open(path, "wb") as fp: fp.write(b"ORIGINAL")
            fetch = self._fetch(_FakeResp([b"partial"], {"Content-Length": "100"}, fail_at=2))
            with self.assertRaises(ConnectionError):
                fetch("https://x.test/a.jpg", path, 0, 1)
            self.assertEqual(open(path, "rb").read(), b"ORIGINAL")
            self.assertEqual([f for f in os.listdir(d) if f.endswith(".part")], [])

    def test_length_mismatch_rejected_and_keeps_existing(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.jpg")
            with open(path, "wb") as fp: fp.write(b"ORIGINAL")
            fetch = self._fetch(_FakeResp([b"short"], {"Content-Length": "100"}))
            with self.assertRaises(IOError):
                fetch("https://x.test/a.jpg", path, 0, 1)
            self.assertEqual(open(path, "rb").read(), b"ORIGINAL")
            self.assertEqual([f for f in os.listdir(d) if f.endswith(".part")], [])

    def test_no_content_length_still_succeeds(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "v.mp4")
            fetch = self._fetch(_FakeResp([b"\x00\x01\x02"], {}))
            fetch("https://x.test/v.mp4", path, 0, 1)
            self.assertEqual(open(path, "rb").read(), b"\x00\x01\x02")


if __name__ == "__main__":
    unittest.main()
