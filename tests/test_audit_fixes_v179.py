# -*- coding: utf-8 -*-
"""2026-11-30 全量审查整改的行为测试 (P0/P1):
分工解析回落链与转写模型跟随分工 (原先只有 AST 字符串断言, P0 正是这样漏过去的 — 本文件全部用真实配置跑行为)、
Config.ini .bak 回退、.bak 上一代轮换、save_config 成败返回。
桩 App 模式同 test_target_simplified_v179 (App.__new__ + 手工 cfg; 必须设 app.lang 防 Tk __getattr__ 递归)。"""
import configparser, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main
from main import App

def make_app(ai=None):
    app = App.__new__(App)
    app.lang = "Chinese"
    c = configparser.ConfigParser(strict=False, interpolation=None)
    c.read_dict({"AI": ai or {}})
    app.cfg = c
    return app

BASE_AI = {"Service": "zhipu", "ZhipuKey": "zk", "ZhipuModel": "glm-4.6",
           "OpenaiKey": "ok", "OpenaiModel": "gpt-x",
           "SiliconflowKey": "sfk", "SiliconflowModel": "sf-m",
           "DeepseekKey": "dk", "DeepseekModel": "ds-m",
           "VoiceModel": "glm-asr-2512",
           "ModelProfiles": json.dumps({
               "openai": [{"model": "whisper-1", "enabled": True}],
               "siliconflow": [{"model": "FunAudioLLM/SenseVoiceSmall", "enabled": True}]})}

class RouteChainTests(unittest.TestCase):
    def test_summary_falls_back_to_chat(self):
        app = make_app(dict(BASE_AI, RouteChat="openai"))
        self.assertEqual(app._ai_cfg_for("summary")["service"], "openai")  # P1: 没设 summary 时回落 chat, 不是当前服务
    def test_summary_explicit_wins(self):
        app = make_app(dict(BASE_AI, RouteChat="openai", RouteSummary="deepseek"))
        self.assertEqual(app._ai_cfg_for("summary")["service"], "deepseek")
    def test_stt_falls_back_to_voice(self):
        app = make_app(dict(BASE_AI, RouteVoice="siliconflow"))
        self.assertEqual(app._ai_cfg_for("stt")["service"], "siliconflow")
    def test_stt_route_model_reaches_transcription(self):
        # P0 回归: 任务分配里给转写选的模型必须真的发出去, 不能永远用 VoiceModel
        app = make_app(dict(BASE_AI, RouteStt="openai", RouteSttModel="whisper-1"))
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(cfg["model"], "whisper-1")
        self.assertEqual(app._voice_send_model(cfg), "whisper-1")
    def test_voice_route_model_follows_via_stt_fallback(self):
        app = make_app(dict(BASE_AI, RouteVoice="siliconflow",
                            RouteVoiceModel="FunAudioLLM/SenseVoiceSmall"))
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(app._voice_send_model(cfg), "FunAudioLLM/SenseVoiceSmall")
    def test_send_model_defaults_to_voice_model(self):
        app = make_app(dict(BASE_AI))
        self.assertEqual(app._voice_send_model(app._ai_cfg()), "glm-asr-2512")
    def test_send_model_ignores_route_without_key(self):
        # 分工服务没 Key 时 _ai_cfg_for 回落当前服务: 不能把当前服务的聊天模型当转写模型发
        ai = dict(BASE_AI, RouteStt="openai", RouteSttModel="whisper-1"); ai["OpenaiKey"] = ""
        app = make_app(ai)
        cfg = app._ai_cfg_for("stt")
        self.assertEqual(cfg["service"], "zhipu")
        self.assertEqual(app._voice_send_model(cfg), "glm-asr-2512")

class ConfigBakTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self._path = os.path.join(self._tmp, "Config.ini")
        self._old = main.CONFIG_PATH
        main.CONFIG_PATH = self._path
    def tearDown(self):
        main.CONFIG_PATH = self._old
    def _app(self):
        app = App.__new__(App); app.lang = "Chinese"; return app
    def test_corrupt_main_recovers_from_bak(self):
        open(self._path, "w", encoding="utf-8").write("garbage without any section header")
        open(self._path + ".bak", "w", encoding="utf-8").write("[AI]\nZhipuKey=bakkey\n")
        app = self._app(); cfg = app.load_config()
        self.assertEqual(cfg.get("AI", "ZhipuKey"), "bakkey")
        self.assertEqual(app.__dict__.get("_config_recovered", ""), "bak")
    def test_corrupt_main_without_bak_marks_fresh(self):
        open(self._path, "w", encoding="utf-8").write("garbage without any section header")
        app = self._app(); cfg = app.load_config()
        self.assertEqual(app.__dict__.get("_config_recovered", ""), "fresh")
        self.assertEqual(cfg.get("Config", "SleepTime"), "80")  # 默认值在
    def test_valid_main_no_marker(self):
        open(self._path, "w", encoding="utf-8").write("[AI]\nZhipuKey=mainkey\n")
        app = self._app(); cfg = app.load_config()
        self.assertEqual(cfg.get("AI", "ZhipuKey"), "mainkey")
        self.assertEqual(app.__dict__.get("_config_recovered", ""), "")
    def test_first_run_no_marker(self):
        app = self._app(); app.load_config()
        self.assertEqual(app.__dict__.get("_config_recovered", ""), "")

class BakRotationTests(unittest.TestCase):
    def test_previous_generation_kept(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.json")
            main._write_with_bak(p, "v1")
            self.assertEqual(open(p, encoding="utf-8").read(), "v1")
            self.assertFalse(os.path.exists(p + ".bak"))  # 第一代没有上一代可留
            main._write_with_bak(p, "v2")
            self.assertEqual(open(p, encoding="utf-8").read(), "v2")
            self.assertEqual(open(p + ".bak", encoding="utf-8").read(), "v1")  # .bak 恒旧一代
            main._write_with_bak(p, "v3")
            self.assertEqual(open(p + ".bak", encoding="utf-8").read(), "v2")

class SaveConfigBoolTests(unittest.TestCase):
    def setUp(self):
        self._old_log = main._log_crash
        main._log_crash = lambda *a: None
    def tearDown(self):
        main._log_crash = self._old_log
    def test_true_on_success(self):
        app = make_app(); app._save_config_inner = lambda: None
        self.assertTrue(app.save_config())
    def test_false_on_failure(self):
        app = make_app()
        def boom(): raise OSError("disk full")
        app._save_config_inner = boom
        self.assertFalse(app.save_config())

if __name__ == "__main__":
    unittest.main()
