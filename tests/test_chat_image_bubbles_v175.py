"""v1.7.5 回归守卫: AI 对话发图不显示修复 — 气泡渲染真实缩略图。

真机根因: 图片有存盘、也发给了 AI, 但 add_bubble 对带图消息只拼一个
「🖼 」前缀, 从不把图画出来。修复: 按 image_paths 读存盘图画缩略图
(单图 240 / 多图 150 三列网格, 点击看大图), 发送路径补传 msg_ref;
缩略图解码走 _ai_chat_thumb_pil, 路径校验与 _restore_payload 同款。
"""
import ast
import os
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _method(tree_root, name):
    for n in ast.walk(tree_root):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(f"method {name} not found")


def _stub(base):
    ns = {"os": os, "BASE": base}
    for name in ("_ai_chat_thumb_pil", "_item_image_paths"):
        exec(ast.get_source_segment(SOURCE, _method(APP, name)), ns)

    class Stub:
        pass

    Stub._ai_chat_thumb_pil = ns["_ai_chat_thumb_pil"]
    Stub._item_image_paths = ns["_item_image_paths"]
    return Stub()


class ThumbPilTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = self._tmp.name
        os.makedirs(os.path.join(self.base, "ai_chat_images"))
        from PIL import Image
        Image.new("RGB", (800, 400), (30, 120, 200)).save(
            os.path.join(self.base, "ai_chat_images", "a" * 32 + ".jpg"), "JPEG")
        self.stub = _stub(self.base)

    def tearDown(self):
        self._tmp.cleanup()

    def test_decodes_and_thumbs(self):
        out = self.stub._ai_chat_thumb_pil("ai_chat_images/" + "a" * 32 + ".jpg", box=200)
        self.assertIsNotNone(out)
        self.assertEqual(out.mode, "RGB")
        self.assertLessEqual(max(out.size), 200)
        self.assertEqual(out.size[0], 200)  # 800x400 等比缩到长边 200

    def test_missing_file_none(self):
        self.assertIsNone(self.stub._ai_chat_thumb_pil("ai_chat_images/" + "b" * 32 + ".jpg"))

    def test_traversal_rejected(self):
        self.assertIsNone(self.stub._ai_chat_thumb_pil("ai_chat_images/../secret.jpg"))
        self.assertIsNone(self.stub._ai_chat_thumb_pil("../ai_chat_images/" + "a" * 32 + ".jpg"))

    def test_outside_dir_rejected(self):
        self.assertIsNone(self.stub._ai_chat_thumb_pil("Config.ini"))
        self.assertIsNone(self.stub._ai_chat_thumb_pil("other/x.jpg"))

    def test_oversize_rejected(self):
        big = os.path.join(self.base, "ai_chat_images", "c" * 32 + ".jpg")
        with open(big, "wb") as f:
            f.truncate(8 * 1024 * 1024 + 1)
        self.assertIsNone(self.stub._ai_chat_thumb_pil("ai_chat_images/" + "c" * 32 + ".jpg"))

    def test_corrupt_file_none(self):
        bad = os.path.join(self.base, "ai_chat_images", "d" * 32 + ".jpg")
        with open(bad, "wb") as f:
            f.write(b"not a jpeg at all")
        self.assertIsNone(self.stub._ai_chat_thumb_pil("ai_chat_images/" + "d" * 32 + ".jpg"))


class WiringTests(unittest.TestCase):
    def test_bubble_renders_thumbs(self):
        seg = ast.get_source_segment(SOURCE, _method(APP, "_build_ai_panel"))
        self.assertIn("def add_bubble(", seg)
        self.assertIn("self._ai_chat_thumb(p, box=box)", seg)
        self.assertIn("row._photos = photos", seg)  # PhotoImage 留引用防回收
        self.assertIn("self._show_chat_image(pp)", seg)  # 点击看大图

    def test_send_passes_msg_ref(self):
        seg = ast.get_source_segment(SOURCE, _method(APP, "_build_ai_panel"))
        self.assertIn('add_bubble("user", disp, msg_ref=user_message)', seg)

    def test_helpers_exist(self):
        for name in ("_ai_chat_thumb_pil", "_ai_chat_thumb", "_show_chat_image"):
            self.assertIsNotNone(_method(APP, name))


if __name__ == "__main__":
    unittest.main()
