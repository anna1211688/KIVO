"""v1.7.3 无水印下载增强的回归守卫: 小红书直连解析 + cookies.txt 合并 + 面板接线。

背景: 小红书/Instagram 等平台对未登录访问收紧后, yt-dlp 走桌面路线必然撞
登录墙 (小红书短链被甩到 /login 页报 Unsupported URL; IG 图片帖报 No video
formats found), 而 Chrome 登录状态又被新版 Chrome 的 App-Bound 加密堵死。
v1.7.3 的对策: 小红书改走内置直连解析 (手机 UA 拉 H5 页 __INITIAL_STATE__,
免登录), 登录文件改走 cookies.txt 导入合并, 报错按签名翻成中文提示。
纯函数用 exec 单测 (不导入 Tk 应用), 接线用 AST 静态检查。
"""
import ast
import json
import pathlib
import unittest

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
unwrap = load_module_function("_dl_unwrap_login_url")
parse_note = load_module_function("_dl_xhs_note_from_html")
_cookie_ns = {}
parse_cookies = load_module_function("_dl_parse_cookies_text", _cookie_ns)
merge_cookies = load_module_function("_dl_merge_cookies_text", _cookie_ns)  # merge 内部要调 parse, 共享命名空间


def note_html(note):
    state = {"note": {"noteDetailMap": {"abc123": {"note": note}}}}
    return "<html><script>window.__INITIAL_STATE__=" + json.dumps(state) + "</script></html>"


class XhsRoutingTest(unittest.TestCase):
    def test_xhs_hosts(self):
        for u in ("https://xhslink.cn/o/7rTbGZQaqk9",
                  "https://www.xiaohongshu.com/discovery/item/6b06a7",
                  "https://www.rednote.com/discovery/item/6b06a7"):
            self.assertTrue(is_xhs(u), u)

    def test_other_hosts_not_xhs(self):
        for u in ("https://www.instagram.com/p/Df3jLX9k_WG/",
                  "https://www.youtube.com/watch?v=x", "", None):
            self.assertFalse(is_xhs(u), u)

    def test_unwrap_login_url(self):
        login = ("https://www.xiaohongshu.com/login?redirectPath="
                 "http%3A%2F%2Fwww.xiaohongshu.com%2Fdiscovery%2Fitem%2Fabc%3Fxsec_token%3DT")
        self.assertEqual(unwrap(login),
                         "https://www.xiaohongshu.com/discovery/item/abc?xsec_token=T")
        plain = "https://www.xiaohongshu.com/discovery/item/abc"
        self.assertEqual(unwrap(plain), plain)


class XhsNoteParseTest(unittest.TestCase):
    def test_image_note_with_infolist_fallback(self):
        note = parse_note(note_html({
            "title": "测试笔记", "desc": "正文",
            "imageList": [
                {"url": "http://sns-webpic-qc.xhscdn.com/x/aaa!h5_1080jpg", "infoList": []},
                {"url": "", "infoList": [
                    {"imageScene": "H5_DTL", "url": "http://sns-webpic-qc.xhscdn.com/x/bbb!h5_1080jpg"}]},
            ]}))
        self.assertEqual(note["title"], "测试笔记")
        self.assertEqual(note["images"], ["http://sns-webpic-qc.xhscdn.com/x/aaa!h5_1080jpg",
                                          "http://sns-webpic-qc.xhscdn.com/x/bbb!h5_1080jpg"])
        self.assertEqual(note["videos"], [])

    def test_video_note_picks_highest_stream(self):
        note = parse_note(note_html({
            "title": "视频笔记", "desc": "",
            "imageList": [{"url": "http://sns-webpic-qc.xhscdn.com/x/cover!h5_1080jpg"}],
            "video": {"media": {"stream": {
                "h264": [{"masterUrl": "http://v/720.mp4", "height": 720},
                         {"masterUrl": "http://v/1080.mp4", "height": 1080}],
                "h265": [{"masterUrl": "http://v/2160.mp4", "height": 2160}]}}}}))
        self.assertEqual(note["videos"], ["http://v/2160.mp4"])

    def test_no_state_or_no_note_returns_none(self):
        self.assertIsNone(parse_note("<html>login page</html>"))
        self.assertIsNone(parse_note(note_html({"title": "没有媒体", "imageList": []})))


class CookiesMergeTest(unittest.TestCase):
    def test_parse_skips_comments_and_bad_lines(self):
        text = ("# Netscape HTTP Cookie File\n"
                "#HttpOnly_.example.com\tTRUE\t/\tFALSE\t1893456000\thttp_only_ck\tv1\n"
                ".example.com\tTRUE\t/\tFALSE\t1893456000\tnormal\tv2\n"
                "not a cookie line\n\n")
        got = parse_cookies(text)
        self.assertEqual(len(got), 2)
        self.assertIn((".example.com", "http_only_ck"), got)
        self.assertIn((".example.com", "normal"), got)

    def test_merge_new_overrides_same_name(self):
        old = ".xiaohongshu.com\tTRUE\t/\tFALSE\t1893456000\ta1\tOLD\n"
        new = (".xiaohongshu.com\tTRUE\t/\tFALSE\t1893456000\ta1\tNEW\n"
               ".instagram.com\tTRUE\t/\tTRUE\t1893456000\tsessionid\tXYZ\n")
        merged, total = merge_cookies(old, new)
        self.assertEqual(total, 2)
        self.assertIn("NEW", merged)
        self.assertNotIn("OLD", merged)


class PanelWiringTest(unittest.TestCase):
    def test_app_methods_exist(self):
        for name in ("_dl_xhs_fetch", "_dl_error_text", "_dl_cookies_path"):
            self.assertIn(name, APP_METHODS)

    def test_panel_uses_direct_and_cookiefile(self):
        body = ast.get_source_segment(SOURCE, APP_METHODS["_build_dl_panel"])
        self.assertIn("work_xhs", body)               # 小红书直连分支
        self.assertIn("_dl_is_xhs_url", body)         # 先直连后兜底的路由
        self.assertIn('"cookiefile"', body)           # 导入的登录文件接入 yt-dlp
        self.assertIn("dl_cookies_import", body)      # 导入按钮文案键
        self.assertIn("_dl_merge_cookies_text", body)  # 导入走合并而非覆盖

    def test_error_text_covers_known_signatures(self):
        body = ast.get_source_segment(SOURCE, APP_METHODS["_dl_error_text"])
        for sig in ("dpapi", "no video formats found", "unsupported url", "could not copy"):
            self.assertIn(sig, body)


if __name__ == "__main__":
    unittest.main()
