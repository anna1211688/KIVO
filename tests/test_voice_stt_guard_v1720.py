# -*- coding: utf-8 -*-
"""v1.7.20 守卫: 转写模型体检 — 聊天/看图模型误选作转写模型时发送前拦截, 1213 人话提示。"""
import configparser
import importlib.util
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()


def _load_app():
    spec = importlib.util.spec_from_file_location("kivo_main_v1720", os.path.join(ROOT, "main.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


App = _load_app()
ZHIPU = {"base": "https://open.bigmodel.cn/api/paas/v4", "key": "k"}
OPENAI = {"base": "https://api.openai.com/v1", "key": "k"}


class TestCheckSttModel(unittest.TestCase):
    def test_zhipu_chat_model_blocked(self):
        msg = App._voice_check_stt_model(ZHIPU, "glm-4v-flash")
        self.assertIn("glm-asr-2512", msg)
        self.assertIn("glm-4v-flash", msg)

    def test_zhipu_asr_passes(self):
        self.assertEqual(App._voice_check_stt_model(ZHIPU, "glm-asr-2512"), "")

    def test_openai_models(self):
        self.assertEqual(App._voice_check_stt_model(OPENAI, "whisper-1"), "")
        self.assertEqual(App._voice_check_stt_model(OPENAI, "gpt-4o-transcribe"), "")
        self.assertIn("whisper-1", App._voice_check_stt_model(OPENAI, "gpt-4o"))

    def test_unknown_provider_not_blocked(self):
        self.assertEqual(App._voice_check_stt_model({"base": "https://a/v1", "key": "k"}, "any-model"), "")

    def test_hint_1213(self):
        self.assertIn("glm-asr-2512", App._voice_error_hint('{"error":{"code":"1213"}}'))


class TestTranscribeFailsFast(unittest.TestCase):
    def test_no_network_when_model_wrong(self):
        app = App.__new__(App)
        cfg = configparser.ConfigParser()
        cfg.add_section("AI"); cfg.set("AI", "VoiceModel", "glm-4v-flash")
        app.cfg = cfg
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"RIFFxxxx"); path = f.name
        try:
            with self.assertRaises(RuntimeError) as cm:
                app._voice_transcribe(path, dict(ZHIPU))
            self.assertIn("glm-asr-2512", str(cm.exception))
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
