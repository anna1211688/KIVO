"""v1.7.9 回归守卫: Gemini 预设默认模型 (gemini-2.0-flash 已被谷歌下线,
用户真机连接测试 404, 谷歌报错指引用 gemini-3.8-flash)。"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class GeminiPresetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_gemini_preset_default_is_current(self):
        name, base, model = self.App._AI_PRESETS["gemini"]
        self.assertEqual(model, "gemini-3.8-flash")
        self.assertNotIn("2.0", model)  # 2.0-flash 已下线, 别再退回去
        self.assertIn("generativelanguage.googleapis.com", base)


if __name__ == "__main__":
    unittest.main()
