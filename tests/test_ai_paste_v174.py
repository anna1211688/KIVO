"""v1.7.4 回归守卫: AI 聊天输入框直接粘贴图片。

_clipboard_image_payload 是纯分类函数 (剪贴板 -> 图/图片文件/无),
用假的 ImageGrab 验三条分支; 接线 (<<Paste>> 绑定 + attach_image 管线)
用 AST 静态检查。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
HELPER = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == "_clipboard_image_payload")
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
PANEL = next(n for n in APP.body if isinstance(n, ast.FunctionDef) and n.name == "_build_ai_panel")
PANEL_SRC = ast.get_source_segment(SOURCE, PANEL)


class _FakeImg:
    def save(self, *a, **k): pass

    def convert(self, mode):
        return ("converted", mode)


def _payload(clip, has_pil=True):
    ns = {"HAS_PIL": has_pil,
          "ImageGrab": type("G", (), {"grabclipboard": staticmethod(lambda: clip)})}
    exec(compile(ast.Module(body=[HELPER], type_ignores=[]), "<paste>", "exec"), ns)
    return ns["_clipboard_image_payload"]()


class ClipboardPayloadTests(unittest.TestCase):
    def test_image_branch(self):
        kind, payload = _payload(_FakeImg())
        self.assertEqual(kind, "image")
        self.assertEqual(payload, ("converted", "RGB"))  # 统一转 RGB, 与选图管线一致

    def test_files_branch_filters_extensions(self):
        kind, payload = _payload(["C:\\a.PNG", "C:\\b.txt", "D:\\c.jpg", "D:\\d.webp"])
        self.assertEqual(kind, "files")
        self.assertEqual(payload, ["C:\\a.PNG", "D:\\c.jpg", "D:\\d.webp"])

    def test_text_or_empty_clipboard_passes_through(self):
        self.assertEqual(_payload(None), (None, None))
        self.assertEqual(_payload([]), (None, None))
        self.assertEqual(_payload(["C:\\notes.txt"]), (None, None))

    def test_no_pil(self):
        self.assertEqual(_payload(_FakeImg(), has_pil=False), (None, None))

    def test_grabclipboard_error_is_safe(self):
        def boom():
            raise RuntimeError("clipboard busy")
        ns = {"HAS_PIL": True, "ImageGrab": type("G", (), {"grabclipboard": staticmethod(boom)})}
        exec(compile(ast.Module(body=[HELPER], type_ignores=[]), "<paste>", "exec"), ns)
        self.assertEqual(ns["_clipboard_image_payload"](), (None, None))


class PasteWiringTests(unittest.TestCase):
    def test_paste_binding(self):
        self.assertIn('inp.bind("<<Paste>>", on_paste)', PANEL_SRC)
        self.assertIn("_clipboard_image_payload()", PANEL_SRC)
        self.assertIn('return "break"', PANEL_SRC)  # 命中图片时截断默认粘贴

    def test_paste_uses_attach_pipeline(self):
        self.assertIn("attach_image(payload)", PANEL_SRC)       # 直接图
        self.assertIn("attach_image(i)", PANEL_SRC)              # 文件图 (后台解码后挂)


if __name__ == "__main__":
    unittest.main()
