"""v1.7.8 回归守卫: 语音转写 1211 修复 (用户真机实测)。

用户的转写走智谱, 面板模型还是默认 whisper-1 (OpenAI 的模型名), 智谱
返回 1211「模型不存在」。修法: 发送前按服务商纠正模型名 (智谱+默认名
-> glm-asr-2512, 用户自填的名字不动), 且 1211/1214 报错翻成人话。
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


class ResolveModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_zhipu_default_becomes_glm_asr(self):
        for base in ("https://open.bigmodel.cn/api/paas/v4", "https://api.z.ai/api/paas/v4"):
            self.assertEqual(self.App._voice_resolve_model({"base": base}, "whisper-1"), "glm-asr-2512")
            self.assertEqual(self.App._voice_resolve_model({"base": base}, ""), "glm-asr-2512")

    def test_user_custom_model_respected(self):
        cfg = {"base": "https://open.bigmodel.cn/api/paas/v4"}
        self.assertEqual(self.App._voice_resolve_model(cfg, "glm-asr-2512"), "glm-asr-2512")
        self.assertEqual(self.App._voice_resolve_model(cfg, "my-custom"), "my-custom")

    def test_openai_compatible_untouched(self):
        cfg = {"base": "https://api.openai.com/v1"}
        self.assertEqual(self.App._voice_resolve_model(cfg, "whisper-1"), "whisper-1")
        self.assertEqual(self.App._voice_resolve_model({}, "whisper-1"), "whisper-1")


class ErrorHintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_1211_hint_names_the_model(self):
        h = self.App._voice_error_hint('{"error":{"code":"1211","message":"模型不存在"}}')
        self.assertIn("glm-asr-2512", h)

    def test_1214_hint(self):
        self.assertIn("wav/mp3", self.App._voice_error_hint('{"error":{"code":"1214"}}'))

    def test_unknown_error_no_hint(self):
        self.assertEqual(self.App._voice_error_hint('{"error":{"code":"9999"}}'), "")
        self.assertEqual(self.App._voice_error_hint(""), "")


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_zhipu_candidates(self):
        c = self.App._voice_model_candidates({"base": "https://open.bigmodel.cn/api/paas/v4"}, "whisper-1")
        self.assertEqual(c[0], "whisper-1")  # 当前值保首位不丢
        self.assertIn("glm-asr-2512", c)

    def test_openai_candidates(self):
        c = self.App._voice_model_candidates({"base": "https://api.openai.com/v1"}, "whisper-1")
        self.assertIn("gpt-4o-transcribe", c)

    def test_custom_current_kept_first(self):
        c = self.App._voice_model_candidates({"base": "https://example.com/v1"}, "my-asr")
        self.assertEqual(c[0], "my-asr")
        self.assertIn("whisper-1", c)


class WiringTests(unittest.TestCase):
    def test_panel_uses_combobox(self):
        seg = ast.get_source_segment(SOURCE, _method("_build_voice_panel"))
        self.assertIn("self._voice_model_combo = ttk.Combobox", seg)
        self.assertIn("self._voice_refresh_model_combo()", seg)  # v1.7.9: 候选改与 AI 助手同款列表, 由刷新函数统一填
        seg2 = ast.get_source_segment(SOURCE, _method("_show_voice_panel"))
        self.assertIn("self._voice_refresh_model_combo()", seg2)
    def test_transcribe_one_resolves_model(self):
        seg = ast.get_source_segment(SOURCE, _method("_voice_transcribe_one"))
        self.assertIn("self._voice_resolve_model(cfg, self._voice_send_model(cfg))", seg)  # v1.7.9 审查整改: 经 _voice_send_model 跟随分工
        self.assertIn("self._voice_error_hint(detail)", seg)


if __name__ == "__main__":
    unittest.main()
