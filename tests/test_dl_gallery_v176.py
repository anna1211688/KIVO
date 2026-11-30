"""v1.7.6 回归守卫: 无水印下载解析画廊。

用户要求: 解析成功后把解析出的图片展示在下面框里, 每张照片下面有
下载按钮, 还有勾选 + 一键批量下载。实现: show_gallery 列缩略图卡
(图/视频), 单张走 gallery_download([i]), 批量走 gal_batch_btn;
单文件抓取 dl_fetch_file 与 work_xhs 整条下载共用; yt-dlp 平台的
单个视频也入画廊, 其下载走 start(True) 原流程。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _method(name):
    for n in ast.walk(APP):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(name)


class DlGalleryTests(unittest.TestCase):
    def setUp(self):
        self.panel = ast.get_source_segment(SOURCE, _method("_build_dl_panel"))

    def test_gallery_helpers_exist(self):
        for name in ("def show_gallery(", "def gallery_download(", "def dl_fetch_file(",
                     "def load_thumbs(", "def resolve_outdir(", "def gallery_batch(",
                     "def show_preview(", "def _open_preview("):
            self.assertIn(name, self.panel)

    def test_preview_button_on_cards(self):
        self.assertIn('text=self.t("dl_preview", "预览")', self.panel)
        self.assertIn("show_preview(gallery[\"items\"][i2])", self.panel)

    def test_work_xhs_uses_shared_fetch_and_gallery(self):
        seg = ast.get_source_segment(SOURCE, _method("work_xhs"))
        self.assertIn("dl_fetch_file(mu, path, i, total)", seg)
        self.assertIn("show_gallery(title, site, items)", seg)

    def test_ytdlp_parse_also_galleries(self):
        self.assertIn('"via": "ytdlp"', self.panel)
        self.assertIn("start(True)  # yt-dlp 平台解析出的就是一个视频文件", self.panel)

    def test_record_tree_removed(self):
        # v1.7.7 用户定版: 「标题/平台/文件」下载记录列表没有实际意义, 整块去掉
        self.assertNotIn("Treeview", self.panel)
        self.assertNotIn("tree.insert", self.panel)

    def test_version_bumped(self):
        self.assertRegex(SOURCE, r'VERSION = "1\.7\.(?:[6-9]|\d{2,})"')  # 画廊自 1.7.6 起; 后续小版本继续带着它 (1.7.10 起两位数)

    def test_ini_keys_both_languages(self):
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        for key in ("dl_sel_all=", "dl_batch=", "dl_one=", "dl_item_image=", "dl_item_video=",
                    "dl_loading_img=", "dl_gallery_hint=", "dl_none_selected=", "dl_saved_word=",
                    "dl_preview=", "dl_no_preview="):
            self.assertIn("\n" + key, "\n" + zh)
            self.assertIn("\n" + key, "\n" + en)


if __name__ == "__main__":
    unittest.main()
