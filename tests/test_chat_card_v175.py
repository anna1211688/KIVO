"""v1.7.5 回归守卫: AI 回复卡四角修复 — 回复合成一张圆角卡。

真机根因 (用户圈出四角): 回复是「直角外框 Frame + 圆角气泡 Canvas」
两层叠放, 气泡画布背景写死页面底色, 四角露出白色缺角, 外框又是直角。
修复: 整卡一张 Canvas (圆角底/文字/分隔线直绘, 图标行同色内嵌 Frame
承载), bubble() 画布背景改跟随父级。功能件按用户要求调整: 复制/朗读/回复/继续/重新生成在, 点赞/点踩/分享去掉。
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


class ChatCardTests(unittest.TestCase):
    def setUp(self):
        self.panel = ast.get_source_segment(SOURCE, _method("_build_ai_panel"))

    def test_single_canvas_card(self):
        self.assertIn("card.create_polygon(_rrect_pts(w, h, 16)", self.panel)
        self.assertIn("card.create_window(13, 9", self.panel)  # v1.7.22: 文字改内嵌只读 Text (仍是单 Canvas 卡)
        self.assertIn("card.create_line(10, text_h + 14", self.panel)
        self.assertIn("card.create_window(4, text_h + 18", self.panel)

    def test_old_two_layer_gone(self):
        self.assertNotIn("wrap = tk.Frame(row, background=BUB_AI)", self.panel)
        self.assertNotIn("bubble(wrap, text, BUB_AI", self.panel)

    def test_bubble_bg_follows_parent(self):
        seg = ast.get_source_segment(SOURCE, _method("bubble"))
        self.assertIn('background=parent.cget("background")', seg)

    def test_all_chips_survive(self):
        for name in ('chip("copy"', 'chip("speak"', 'chip("ask"', 'chip("regen"'):
            self.assertIn(name, self.panel)
        self.assertIn('last_regen["lbl"] = chip("regen"', self.panel)  # 摘旧 regen 的引用还在
        self.assertIn('self.t("ai_continue", "继续")', self.panel)

    def test_thumbs_and_share_removed(self):
        # 用户要求: 点赞/点踩/分享没实际作用, 去掉; 分享的位置先改「回复」, v1.7.7 再改豆包式「追问」
        for gone in ('chip("share"', 'chip("up_on"', 'chip("down_on"', "_ai_fb", "do_share"):
            self.assertNotIn(gone, self.panel)
        self.assertIn("def do_ask(t=text):", self.panel)
        self.assertIn("【追问: {q}】", self.panel)  # 发送时引用头拼进消息 (见 test_ai_ask_v177)
        self.assertIn('"ask": _chip_icon(_draw_quote)', SOURCE)

    def test_card_min_width_for_chips(self):
        self.assertIn("acts_min = 3 * 34", self.panel)  # 短回复时卡不能窄于图标行 (现 3 个常驻图标)


if __name__ == "__main__":
    unittest.main()
