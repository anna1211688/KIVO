"""v1.7.9 回归守卫: AI 服务设置整理 + 任务分配改名 (用户要求)。

①谷歌已下线模型 (gemini-1.5-/2.0- 整代) 在各读取点被剔除/纠正, 不再堆在
模型列表里、也不再被故障切换拿去撞 404; ②已存配置里的下线模型名在
_ai_cfg 读取时自动纠正为现行默认; ③任务分配的「AI 聊天」改名「AI 助手」。
"""
import ast
import configparser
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


def _app_cls():
    import importlib.util
    spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


class RetiredTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.App = _app_cls()

    def test_retired_prefixes(self):
        r = self.App._ai_model_retired
        self.assertTrue(r("gemini", "gemini-2.0-flash"))
        self.assertTrue(r("gemini", "gemini-2.0-flash-lite"))
        self.assertTrue(r("gemini", "gemini-1.5-pro"))
        self.assertFalse(r("gemini", "gemini-3.8-flash"))
        self.assertFalse(r("gemini", "gemini-2.5-flash"))
        self.assertFalse(r("zhipu", "gemini-2.0-flash"))  # 前缀表只管谷歌自家
        self.assertFalse(r("gemini", ""))
        self.assertFalse(r(None, "gemini-2.0-flash"))

    def test_filter_rows(self):
        rows = [{"model": "gemini-2.0-flash", "enabled": True},
                {"model": "gemini-3.8-flash", "enabled": True},
                {"model": "gemini-1.5-flash", "enabled": False},
                {"model": "gemini-2.5-pro", "enabled": False}]
        out = self.App._ai_filter_rows("gemini", rows)
        self.assertEqual([r["model"] for r in out], ["gemini-3.8-flash", "gemini-2.5-pro"])
        self.assertEqual(self.App._ai_filter_rows("zhipu", rows), rows)  # 别家不动
        self.assertEqual(self.App._ai_filter_rows("gemini", "junk"), "junk")

    def test_cfg_remaps_retired_saved_model(self):
        app = self.App.__new__(self.App)
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_dict({"AI": {"Service": "gemini", "GeminiKey": "k", "GeminiModel": "gemini-2.0-flash"}})
        app.cfg = cfg
        self.assertEqual(app._ai_cfg("gemini")["model"], "gemini-3.8-flash")
        cfg.set("AI", "GeminiModel", "gemini-2.5-pro")
        self.assertEqual(app._ai_cfg("gemini")["model"], "gemini-2.5-pro")  # 现行模型不碰


class WiringTests(unittest.TestCase):
    def test_filter_applied_at_readers(self):
        self.assertGreaterEqual(SOURCE.count("_ai_filter_rows("), 5)  # 定义1 + 四处读取点 (含定义处调用自身不计)
        for name in ("_build_ai_form", "_ai_cfg_for"):
            seg = ast.get_source_segment(SOURCE, _method(name))
            self.assertIn("_ai_filter_rows", seg, name)

    def test_route_renamed(self):
        self.assertIn('("RouteChat", "ai_route_chat", "AI 助手")', SOURCE)
        zh = (ROOT / "Chinese.ini").read_text(encoding="utf-8")
        en = (ROOT / "English.ini").read_text(encoding="utf-8")
        self.assertIn("\nai_route_chat=AI 助手", "\n" + zh)
        self.assertIn("\nai_route_chat=AI Assistant", "\n" + en)


if __name__ == "__main__":
    unittest.main()
