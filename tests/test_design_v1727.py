# -*- coding: utf-8 -*-
"""v1.7.27 守卫: Showcase/HIG 落地 — 开关一致性、语义色收编、启动页跟随主题。

- 二进制「设置型」开关必须用 iOS 开关样式 (Switch / SwitchCard), 不许退回旧复选框;
- 「选择型」复选框 (全选/逐项勾选) 保留 Card.TCheckbutton, 防过度改造;
- 三个曾硬编码的状态色不许再以字面量出现 (深色下对比度不达标);
- 启动页不许再硬编码白底 (深色模式下闪白)。
"""
import io
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = io.open(os.path.join(HERE, "..", "main.py"), encoding="utf-8").read()


def _seg(start, end):
    i = SRC.index(start)
    j = SRC.index(end, i)
    return SRC[i:j]


class TestSwitchConsistency(unittest.TestCase):
    def test_switchcard_style_registered(self):
        self.assertIn('st.configure("SwitchCard.TCheckbutton", background=self.UI_SURFACE', SRC)
        self.assertIn('st.layout("SwitchCard.TCheckbutton"', SRC)

    def test_settings_switches_use_switch_styles(self):
        # 剪贴板顺序粘贴两项 (白卡 -> SwitchCard)
        self.assertIn('text=self.t("paste_enter"', SRC)
        seg = _seg('text=self.t("paste_enter"', ".pack(")
        self.assertIn('style="SwitchCard.TCheckbutton"', seg)
        seg = _seg('text=self.t("paste_remove"', ".pack(")
        self.assertIn('style="SwitchCard.TCheckbutton"', seg)
        # 下载面板两项 (白卡 -> SwitchCard)
        seg = _seg('text=self.t("dl_chrome"', ".pack(")
        self.assertIn('style="SwitchCard.TCheckbutton"', seg)
        seg = _seg('variable=ask_var, command=on_ask_toggle', ".pack(")
        self.assertIn('style="SwitchCard.TCheckbutton"', seg)
        # AI 模型中心自动切换 (无样式 -> Switch)
        seg = _seg('variable=fallback_var', ".pack(")
        self.assertIn('style="Switch.TCheckbutton"', seg)
        # 截图翻译对照窗「对照翻译」(无样式 -> SwitchCard)
        seg = _seg('ttk.Checkbutton(head, text=self.t("tr_compare"', ".pack(")
        self.assertIn('style="SwitchCard.TCheckbutton"', seg)

    def test_selection_checkboxes_kept(self):
        # 全选是选择型语义, 保留 Card 复选框
        seg = _seg('text=self.t("dl_sel_all", "全选")', "\n")
        self.assertIn('style="Card.TCheckbutton"', seg)


class TestSemanticColors(unittest.TestCase):
    def test_no_hardcoded_status_colors(self):
        # 注: #1F9D66 在 _SOLID 图标色板里是「翻译」功能图标色 (图形色, 用户定版), 不在禁用之列;
        # 禁的是状态/文字语义色字面量。用短断言避免失败时倾倒整个源码。
        for hexv in ("#1673D1", "#D64545", "#B26A00"):
            self.assertTrue(hexv not in SRC, f"hardcoded {hexv}")
        seg = _seg("def _daypart", "def _clock_convert")
        self.assertTrue("#1F9D66" not in seg, "daypart green hardcoded")

    def test_status_labels_use_tokens(self):
        seg = _seg("ttk.Label(test_tab, textvariable=test_var, foreground=", "\n")
        self.assertIn("self.UI_ACCENT_TEXT", seg)
        seg = _seg('textvariable=self._conv_warn', "\n")
        self.assertIn("self.UI_DANGER", seg)
        seg = _seg("def _daypart", "def _clock_convert")
        self.assertIn("self.UI_SUCCESS", seg)
        self.assertIn("self.UI_WARNING", seg)
        self.assertIn("self.UI_DANGER", seg)


class TestSplashFollowsTheme(unittest.TestCase):
    def test_splash_no_hardcoded_white(self):
        seg = _seg("def _make_splash", "def _close_splash")
        self.assertNotIn('"#FFFFFF"', seg)
        self.assertIn("background=self.UI_SURFACE", seg)


if __name__ == "__main__":
    unittest.main()
