"""v1.7.4 回归守卫: 检查更新改走网页直连 (用户反馈"更新检测总是失败")。

根因: 旧顺序先打 api.github.com, 它在不少网络下连不上; 改为先探
github.com 的 releases/latest 跳转拿版号, 安装包地址按发布命名规则
直拼 (已对真实仓库 v1.7.2 资产验证存在), API 降为兜底。
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _fn(name):
    return next(n for n in APP.body if isinstance(n, ast.FunctionDef) and n.name == name)


def _statics(*names):
    ns = {}
    body = []
    for name in names:
        node = _fn(name)
        import copy
        node = copy.deepcopy(node)
        node.decorator_list = []
        body.append(node)
    exec(compile(ast.Module(body=body, type_ignores=[]), "<upd>", "exec"), ns)
    return ns


class TagAndUrlTests(unittest.TestCase):
    def setUp(self):
        ns = _statics("_tag_from_location", "_release_from_tag")
        self.tag_from = ns["_tag_from_location"]
        self.from_tag = ns["_release_from_tag"]

    def test_tag_from_location(self):
        self.assertEqual(
            self.tag_from("https://github.com/anna1211688/KIVO/releases/tag/v1.7.2"), "v1.7.2")
        self.assertEqual(
            self.tag_from("https://github.com/anna1211688/KIVO/releases/tag/v1.7.4/"), "v1.7.4")
        self.assertEqual(self.tag_from("https://github.com/anna1211688/KIVO/releases"), "")
        self.assertEqual(self.tag_from(""), "")
        self.assertEqual(self.tag_from(None), "")

    def test_release_from_tag_urls(self):
        # 这组地址已对真实仓库验证: /releases/latest 302 到 tag 页, 直拼资产 302 存在
        html, setup, name, sig = self.from_tag("v1.7.4", "https://github.com/anna1211688/KIVO")
        self.assertEqual(html, "https://github.com/anna1211688/KIVO/releases/tag/v1.7.4")
        self.assertEqual(name, "KIVO-Setup-1.7.4.exe")
        self.assertEqual(
            setup, "https://github.com/anna1211688/KIVO/releases/download/v1.7.4/KIVO-Setup-1.7.4.exe")
        self.assertEqual(sig, setup + ".sig")


class FetchOrderTests(unittest.TestCase):
    def test_web_first_api_fallback(self):
        seg = ast.get_source_segment(SOURCE, _fn("_fetch_latest_release"))
        # 网页探测在 API 兜底之前
        self.assertLess(seg.index("_probe_latest_tag"), seg.index("_fetch_release_via_api"))
        self.assertIn("_probe_latest_tag_follow", seg)     # 第二种探法 (跟随跳转看落点)
        self.assertIn("_release_from_tag", seg)            # 探到版号直拼资产地址
        self.assertIn(r"v?\d+\.\d+\.\d+", seg)             # 版号格式守卫, 防怪跳转

    def test_follow_probe_uses_final_url(self):
        seg = ast.get_source_segment(SOURCE, _fn("_probe_latest_tag_follow"))
        self.assertIn("_open_url_loose", seg)
        self.assertIn("geturl()", seg)

    def test_release_page_constant_is_web_address(self):
        assigns = {t.id: n.value.value for n in APP.body if isinstance(n, ast.Assign)
                   for t in n.targets if isinstance(t, ast.Name) and isinstance(n.value, ast.Constant)}
        self.assertEqual(assigns["_RELEASE_PAGE"], "https://github.com/anna1211688/KIVO/releases/latest")
        self.assertEqual(assigns["_RELEASE_API"], "https://api.github.com/repos/anna1211688/KIVO/releases/latest")


class ManifestSafetyTests(unittest.TestCase):
    def test_manifest_response_is_bounded_and_version_pinned(self):
        seg = ast.get_source_segment(SOURCE, _fn("_upd_install"))
        self.assertIn("sr.read(1024 * 1024 + 1)", seg)
        self.assertIn('if len(manifest_raw) > 1024 * 1024', seg)
        self.assertIn('if not isinstance(mani, dict)', seg)
        self.assertIn('if manifest_version != ver', seg)
        self.assertIn('raise OSError("version mismatch")', seg)


if __name__ == "__main__":
    unittest.main()
