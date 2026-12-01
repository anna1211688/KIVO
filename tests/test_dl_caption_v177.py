"""v1.7.7 回归守卫: 无水印下载标题/文案区 + 复制按钮。

用户圈出下载记录区要求: 显示解析出来的标题和文案, 并添加复制按钮。
实现: XHS 解析器补提取 desc; yt-dlp 路径用 description; 面板下方
标题/文案区 (show_caption 填充), 复制标题/复制文案走 clip_set。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)


def _func(name):
    for n in ast.walk(TREE):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(name)


class DlCaptionTests(unittest.TestCase):
    def test_parser_extracts_desc(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main_cap", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        import sys
        sys.modules.setdefault("kivo_main_cap", mod)
        spec.loader.exec_module(mod)
        html = ('<script>window.__INITIAL_STATE__={"note":{"noteDetailMap":{"1":{"note":'
                '{"title":"小脸这个嫩","desc":"小脸这个嫩\\n第二行文案 #话题",'
                '"imageList":[{"url":"http://x/1.jpg"}]}}}}}</script>')
        note = mod._dl_xhs_note_from_html(html)
        self.assertIsNotNone(note)
        self.assertEqual(note["title"], "小脸这个嫩")
        self.assertEqual(note["desc"], "小脸这个嫩\n第二行文案 #话题")
        self.assertEqual(note["images"], ["http://x/1.jpg"])

    def test_panel_wiring(self):
        panel = ast.get_source_segment(SOURCE, _func("_build_dl_panel"))
        self.assertIn("def show_caption(", panel)
        self.assertIn("def copy_caption(", panel)
        self.assertIn('show_caption(title, (info.get("description")', panel)
        seg = ast.get_source_segment(SOURCE, _func("work_xhs"))
        self.assertIn('note.get("desc")', seg)
        self.assertIn("show_caption(title, desc)", seg)

    def test_version_bumped(self):
        self.assertIn('VERSION = "1.7.17"', SOURCE)  # 版本哨兵: 随当前版本推进 (v1.7.7 时钉 1.7.7)

    def test_ini_keys_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        for key in ("dl_cap_title=", "dl_cap_desc=", "dl_copy_title=", "dl_copy_desc=", "dl_cap_empty="):
            self.assertIn("\n" + key, "\n" + zh)
            self.assertIn("\n" + key, "\n" + en)


if __name__ == "__main__":
    unittest.main()
