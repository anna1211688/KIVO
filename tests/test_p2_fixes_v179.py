# -*- coding: utf-8 -*-
"""2026-12-01 审查 P2 整改的行为测试: Retry-After 钳制、脱敏对齐、crash.log 落盘脱敏、
known_case 大小写落盘、顶栏/转写共用模型列表。桩 App 模式同 test_audit_fixes_v179。"""
import configparser, datetime, email.utils, json, os, sys, tempfile, unittest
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

class RetryAfterTests(unittest.TestCase):
    def test_numeric_ok_and_clamped(self):
        self.assertEqual(App._parse_retry_after("5"), 5.0)
        self.assertIsNone(App._parse_retry_after("45"))  # 数字形式超 30 返回 None (原有行为)
    def test_date_form_clamped(self):
        future = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=3600)
        self.assertIsNone(App._parse_retry_after(email.utils.format_datetime(future)))  # P2: 日期形式原先不钳制
        soon = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=10)
        v = App._parse_retry_after(email.utils.format_datetime(soon))
        self.assertTrue(0 <= v <= 30)
    def test_garbage(self):
        self.assertIsNone(App._parse_retry_after("soon"))
        self.assertIsNone(App._parse_retry_after(""))

class RedactSecretsTests(unittest.TestCase):
    def test_exact_secret_replaced(self):
        out = main._redact_secrets("GET https://x.test/?key=MYSECRETKEY99&y=1", "MYSECRETKEY99")
        self.assertNotIn("MYSECRETKEY99", out)
    def test_google_and_github_shapes(self):
        self.assertNotIn("AIza" + "A" * 20, main._redact_secrets("k=AIza" + "A" * 20))
        self.assertNotIn("ghp_" + "a" * 20, main._redact_secrets("t ghp_" + "a" * 20))
        self.assertNotIn("sk-abcdefgh123", main._redact_secrets("sk-abcdefgh123"))
    def test_no_secret_arg_still_works(self):
        self.assertIn("Bearer ***", main._redact_secrets("Authorization: Bearer abcdef123456"))

class CrashLogRedactTests(unittest.TestCase):
    def test_log_file_is_redacted(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "crash.log")
            old = main.CRASH_LOG_PATH
            main.CRASH_LOG_PATH = p; main._crash_seen.clear()
            try:
                try: raise ValueError("boom sk-abcdef123456789 end")
                except ValueError: main._log_crash("p2-test", *sys.exc_info())
                text = open(p, encoding="utf-8").read()
            finally:
                main.CRASH_LOG_PATH = old; main._crash_seen.clear()
            self.assertNotIn("sk-abcdef123456789", text)
            self.assertIn("sk-***", text)

class KnownCaseTests(unittest.TestCase):
    def test_new_route_keys_written_with_proper_case(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "Config.ini")
            open(p, "w", encoding="utf-8").write("[AI]\nService=zhipu\n[Snip]\nTransTarget=zh-CN\n")
            old = main.CONFIG_PATH; main.CONFIG_PATH = p
            try:
                app = make_app({"Service": "zhipu", "RouteStt": "openai", "RouteSttModel": "whisper-1"})
                app.cfg.read_dict({"Snip": {"TgtSimplified179": "1"}})
                app._save_config_inner()
                text = open(p, encoding="utf-8").read()
            finally:
                main.CONFIG_PATH = old
            self.assertIn("RouteStt=openai", text)
            self.assertIn("RouteSttModel=whisper-1", text)
            self.assertIn("TgtSimplified179=1", text)
            self.assertNotIn("routestt=", text)

class SharedChoiceListTests(unittest.TestCase):
    AI = {"Service": "zhipu", "ZhipuKey": "zk", "ZhipuModel": "glm-4.6",
          "OpenaiKey": "ok", "OpenaiModel": "gpt-x", "VoiceModel": "glm-asr-2512",
          "ModelProfiles": json.dumps({"openai": [{"model": "whisper-1", "enabled": True}]})}
    def test_helper_lists_keyed_profiles(self):
        app = make_app(dict(self.AI))
        values, mp = app._ai_model_choice_list()
        self.assertIn(("openai", "gpt-x"), mp.values())
        self.assertIn(("openai", "whisper-1"), mp.values())
        self.assertTrue(all(" · " in v for v in values))
    def test_voice_choices_extend_shared_list(self):
        app = make_app(dict(self.AI))
        shared, _mp = app._ai_model_choice_list()
        values, _mp2 = app._voice_model_choices()
        for v in shared: self.assertIn(v, values)  # 顶栏有的转写下拉都有 (同款)
        self.assertIn("glm-asr-2512", values)  # 当前转写服务商的 ASR 裸名候选附后

if __name__ == "__main__":
    unittest.main()
