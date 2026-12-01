# -*- coding: utf-8 -*-
"""v1.7.21 守卫: 面板保存转写模型必须同步 RouteSttModel (分工优先于 VoiceModel, 不同步等于没改)。"""
import configparser
import importlib.util
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_app():
    spec = importlib.util.spec_from_file_location("kivo_main_v1721", os.path.join(ROOT, "main.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


class _Var:
    def __init__(self, v=""):
        self._v = v
    def get(self):
        return self._v
    def set(self, v):
        self._v = v


class TestVoiceModelSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.App = _load_app()

    def _app(self, route_model="glm-4v-flash"):
        app = self.App.__new__(self.App)
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_dict({"AI": {
            "Service": "zhipu", "ZhipuKey": "k1", "ZhipuModel": "glm-4v-flash",
            "ZhipuBase": "https://open.bigmodel.cn/api/paas/v4",
            "ModelProfiles": json.dumps({"zhipu": [{"model": "glm-4v-flash", "enabled": True},
                                                    {"model": "glm-asr-2512", "enabled": True}]}),
            "VoiceModel": "glm-4v-flash",
            "RouteStt": "zhipu", "RouteSttModel": route_model}})
        app.cfg = cfg
        app.lang = "Chinese"
        app.save_config = lambda: None
        app._voice_model_var = _Var("glm-asr-2512")
        app._voice_model_map = {}
        return app

    def test_save_syncs_route_model(self):
        app = self._app()
        app._voice_save_stt_model("glm-asr-2512")
        self.assertEqual(app.cfg.get("AI", "VoiceModel"), "glm-asr-2512")
        self.assertEqual(app.cfg.get("AI", "RouteSttModel"), "glm-asr-2512")

    def test_save_without_route_creates_none(self):
        app = self._app()
        app.cfg.remove_option("AI", "RouteStt")
        app.cfg.remove_option("AI", "RouteSttModel")
        app._voice_save_stt_model("glm-asr-2512")
        self.assertEqual(app.cfg.get("AI", "RouteSttModel", fallback=""), "")

    def test_bare_pick_saves_and_syncs(self):
        app = self._app()
        app._voice_model_picked()  # 裸名 glm-asr-2512 (map 里没有它)
        self.assertEqual(app.cfg.get("AI", "VoiceModel"), "glm-asr-2512")
        self.assertEqual(app.cfg.get("AI", "RouteSttModel"), "glm-asr-2512")

    def test_user_bug_scenario_end_to_end(self):
        # 用户真机状态: 分工模型 glm-4v-flash 压住面板 VoiceModel — 开始时保存一次后, 实际发送模型必须变对
        app = self._app(route_model="glm-4v-flash")
        app._voice_save_stt_model(app._voice_model_effective())  # _voice_start 的第一步
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(app._voice_send_model(cfg), "glm-asr-2512")
        self.assertEqual(app._voice_check_stt_model(cfg, app._voice_send_model(cfg)), "")


if __name__ == "__main__":
    unittest.main()


class TestRouteSttChoices(unittest.TestCase):
    def test_stt_row_offers_asr_models(self):
        import ast
        tree = ast.parse(open(os.path.join(ROOT, "main.py"), encoding="utf-8").read())
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_build_ai_form")
        seg = ast.get_source_segment(open(os.path.join(ROOT, "main.py"), encoding="utf-8").read(), fn)
        self.assertIn("_add_stt_choices", seg)
        self.assertIn('rk == "RouteStt"', seg)
        self.assertIn("_VOICE_ASR_MODELS", seg)
