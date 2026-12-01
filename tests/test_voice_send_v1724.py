# -*- coding: utf-8 -*-
"""v1.7.24 守卫: 转写发送模型的最终语义 — 复刻用户真机配置 (档案里没有 ASR 模型) 的全部状态。
旧测试的档案夹具里恰好有 glm-asr-2512, 把档案否决这条路盖住了; 本文件故意用「只有聊天模型」的档案。"""
import configparser
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main
from main import App


def make_app(ai):
    app = App.__new__(App)
    app.lang = "Chinese"
    c = configparser.ConfigParser(strict=False, interpolation=None)
    c.read_dict({"AI": ai})
    app.cfg = c
    app.save_config = lambda: None
    return app


BASE = {"Service": "zhipu", "ZhipuKey": "zk", "ZhipuModel": "glm-4v-flash",
        "ZhipuBase": "https://open.bigmodel.cn/api/paas/v4",
        "OpenaiKey": "ok", "OpenaiModel": "gpt-x", "OpenaiBase": "https://api.openai.com/v1",
        "VoiceModel": "glm-asr-2512",
        # 关键: 档案里只有聊天模型, 没有任何 ASR 模型 (用户真机就是这样)
        "ModelProfiles": json.dumps({"zhipu": [{"model": "glm-4v-flash", "enabled": True}],
                                     "openai": [{"model": "gpt-x", "enabled": True}]})}


class TestSendModelFinalSemantics(unittest.TestCase):
    def _send(self, app):
        cfg = app._ai_cfg_for("stt")
        return app._voice_resolve_model(cfg, app._voice_send_model(cfg))

    def test_state_a_route_stt_holds_chat_model(self):
        app = make_app(dict(BASE, RouteStt="zhipu", RouteSttModel="glm-4v-flash"))
        self.assertEqual(self._send(app), "glm-asr-2512")

    def test_state_b_legacy_voice_route_holds_chat_model(self):
        app = make_app(dict(BASE, RouteVoice="zhipu", RouteVoiceModel="glm-4v-flash"))
        self.assertEqual(self._send(app), "glm-asr-2512")

    def test_settings_picked_asr_route_works_without_profile(self):
        app = make_app(dict(BASE, RouteStt="zhipu", RouteSttModel="glm-asr-2512"))
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(cfg["model"], "glm-asr-2512")  # 档案否决已绕开
        self.assertEqual(self._send(app), "glm-asr-2512")

    def test_valid_route_still_wins_over_panel(self):
        app = make_app(dict(BASE, RouteStt="openai", RouteSttModel="whisper-1"))
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(app._voice_send_model(cfg), "whisper-1")

    def test_chat_route_still_profile_gated(self):
        app = make_app(dict(BASE, RouteChat="openai", RouteChatModel="not-in-profiles"))
        self.assertEqual(app._ai_cfg_for("chat")["model"], "gpt-x")  # 聊天分工照旧受档案校验

    def test_guard_passes_for_user_state(self):
        app = make_app(dict(BASE, RouteStt="zhipu", RouteSttModel="glm-4v-flash"))
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(app._voice_check_stt_model(cfg, self._send(app)), "")


if __name__ == "__main__":
    unittest.main()
