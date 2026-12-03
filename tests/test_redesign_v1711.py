# -*- coding: utf-8 -*-
"""v1.7.11 苹果式视觉重设计守卫: 令牌定版值 / Lucide 图标资产完整性 / 图标管线行为 / 导航图标拆分。
只验视觉层: 不触碰任何功能路径。"""
import base64, io, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
SOURCE = open(os.path.join(os.path.dirname(__file__), "..", "main.py"), encoding="utf-8").read()

import main as K


def _png_size(b64):
    from PIL import Image
    im = Image.open(io.BytesIO(base64.b64decode(b64)))
    return im.size, im.mode


class TokenTests(unittest.TestCase):
    def test_light_tokens(self):
        A = K.App
        self.assertEqual(A.UI_BG, "#F5F5F7")
        self.assertEqual(A.UI_TEXT, "#1D1D1F")
        self.assertEqual(A.UI_BORDER, "#E0E0E0")
        self.assertEqual(A.UI_SEP, "#EDEDF0")
        self.assertEqual(A.UI_BORDER_STRONG, "#C7C7CC")
        self.assertEqual(A.UI_ACCENT, "#007AFF")
        self.assertEqual(A.UI_ACCENT_TEXT, "#0066CC")
        self.assertEqual(A.UI_ACCENT_HOVER, "#0A84FF")
        self.assertEqual(A.UI_ACCENT_PRESS, "#0066CC")
        self.assertEqual(A.UI_DANGER, "#D70015")
        self.assertEqual(A.UI_SUCCESS, "#248A3D")
        self.assertEqual(A.UI_HOVER, "#F0F0F2")
        self.assertEqual(A.UI_PRESS, "#E8E8EC")
        # 用户定版不动: 侧栏选中品牌蓝
        self.assertEqual(A.UI_SIDE_ACTIVE_BG, "#D6E6FF")
        self.assertEqual(A.UI_SIDE_ACTIVE_TEXT, "#007AFF")
        self.assertEqual(A.UI_MUTED, "#6E6E73")

    def test_dark_tokens_parity_and_ladder(self):
        A = K.App
        light = {k for k in vars(A) if k.startswith("UI_")}
        self.assertTrue(light <= set(A.THEME_DARK), f"深色表缺键: {light - set(A.THEME_DARK)}")
        D = A.THEME_DARK
        self.assertEqual(D["UI_BG"], "#191A1C")
        self.assertEqual(D["UI_SURFACE"], "#222326")
        self.assertEqual(D["UI_SOFT"], "#2C2D31")
        self.assertEqual(D["UI_ACCENT_TEXT"], "#2997FF")
        self.assertEqual(D["UI_SIDE_ACTIVE_BG"], "#1E3A5F")


class IconAssetTests(unittest.TestCase):
    def test_btn_icons_are_lucide_44px(self):
        expect = {"copy", "phrases", "translate", "ai", "browser", "fx", "clock", "calc",
                  "download", "gear", "star", "voice", "timer", "window"}
        self.assertEqual(set(K._BTN_ICONS_B64), expect)
        for name, b64 in K._BTN_ICONS_B64.items():
            size, mode = _png_size(b64)
            self.assertEqual(size, (44, 44), name)
            self.assertEqual(mode, "RGBA", name)

    def test_lucide_masters_96px(self):
        self.assertGreaterEqual(len(K._LUCIDE_B64), 28)
        for name in ("pin", "pencil", "trash", "copy", "quote", "volume-2", "refresh-ccw",
                     "sparkles", "inbox", "clipboard", "message-square-quote"):
            self.assertIn(name, K._LUCIDE_B64)
            size, _ = _png_size(K._LUCIDE_B64[name])
            self.assertEqual(size, (96, 96), name)

    def test_round2_structure(self):
        # 第二轮结构级放大 (用户反馈第一轮变化不明显): 侧栏/导航/圆角/标题定版值
        A = K.App
        self.assertEqual((A.R_CARD, A.R_BTN, A.R_INPUT), (16, 10, 10))
        self.assertEqual(A.TYPE["page"], 18)
        self.assertEqual(A.TYPE["card"], 12)
        self.assertIn("width=232", SOURCE)
        self.assertIn("width=204, height=44", SOURCE)

    def test_dark_surfaces_follow_tokens(self):
        # 深色修复守卫: 卡片背板默认色/圆角走令牌, 不许再写死 #FFFFFF (深色下顶白壳的根源)
        seg = SOURCE[SOURCE.find("def _rounded_backing"):SOURCE.find("def _panel_title")]
        self.assertIn("if fill is None: fill = self.UI_SURFACE", seg)
        self.assertIn("if radius is None: radius = self.R_CARD", seg)
        self.assertNotIn('fill="#FFFFFF"', seg)  # 只查背板函数段 (发送钮白字等正当 fill 不在段内)
        self.assertIn("type(self)._DARK = True", SOURCE)
        self.assertIn('CHAT_BG, BUB_AI, TXT_MUTED = self.UI_SURFACE', SOURCE)

    def test_solid_color_icons(self):
        # 定版图标呈现: 实心彩色方块 + 白色 glyph (用户定调: 可用任何颜色, 不保持单色线条, 苹果风即可)
        _ns = SOURCE.find("def _nav_icon")
        nav_seg = SOURCE[_ns:_ns + 2600]  # _btn_icon 定义在 _nav_icon 之前, 不能拿它当右界
        self.assertIn("_SOLID", nav_seg)
        self.assertIn('"#FFFFFF"', nav_seg)
        tool_seg = SOURCE[SOURCE.find("def _tool_icon"):SOURCE.find("def _nav_icon")]
        self.assertIn('fill=fg', tool_seg)
        self.assertIn('"#FFFFFF"', tool_seg)

    def test_nav_icon_split(self):
        # 番茄钟/窗口管理不再与时间天气/设置共用图标
        self.assertIn('_nav("pomo", self.t("pomo_title", "番茄钟"), "timer"', SOURCE)
        self.assertIn('_nav("winman", self.t("wm_title", "窗口管理"), "window"', SOURCE)


class IconPipelineTests(unittest.TestCase):
    def _app(self):
        app = K.App.__new__(K.App)
        app.lang = "zh"
        return app

    def test_glyph_tint_and_alpha(self):
        app = self._app()
        g = app._lucide_pil("copy", 48, "#112233")
        self.assertIsNotNone(g)
        self.assertEqual(g.size, (48, 48))
        alpha = g.getchannel("A")
        self.assertGreater(alpha.getextrema()[1], 200)  # 有实心描线
        # 染色正确: 不透明像素的 RGB 应为给定色 (Pillow 对 RGBA 缩放走预乘 alpha, 允许 ±6 取整误差)
        px = [g.getpixel((x, y)) for x in range(48) for y in range(48)]
        solid = [p for p in px if p[3] > 250]
        self.assertTrue(solid)
        self.assertTrue(all(abs(p[0] - 0x11) <= 6 and abs(p[1] - 0x22) <= 6 and abs(p[2] - 0x33) <= 6
                            for p in solid))

    def test_stamp_icon_paints(self):
        app = self._app()
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
        d = ImageDraw.Draw(im); d._im = im
        app._stamp_icon(d, "trash", "#D70015")
        self.assertGreater(im.getchannel("A").getextrema()[1], 200)

    def test_draw_functions_kept_and_stamped(self):
        # _draw_* 函数名/签名是既有契约 (旧测试钉 _draw_quote 与 _chip_icon(_draw_quote)); 身体改走 Lucide
        for fn in ("_draw_pin", "_draw_pencil", "_draw_trash", "_draw_copy", "_draw_quote",
                   "_draw_speak", "_draw_regen", "_draw_up", "_draw_down"):
            self.assertIn(f"def {fn}(d", SOURCE)
        self.assertIn('"ask": _chip_icon(_draw_quote)', SOURCE)
        self.assertIn('self._stamp_icon(d, "quote", color or self.UI_MUTED)', SOURCE)  # v1.7.29: 默认色收编 UI_MUTED
        self.assertIn('self._stamp_icon(d, "trash", self.UI_DANGER)', SOURCE)


if __name__ == "__main__":
    unittest.main()
