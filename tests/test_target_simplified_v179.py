"""v1.7.9 回归守卫: 所有翻译默认目标语言改简体中文 (用户定版)。

代码默认值本来就是 zh-CN, 但用户老配置里存着 zh-TW, 所有翻译入口
(截图/文本/迷你/复制即译都读 [Snip] TransTarget) 全跟着走繁体。
修法: 一次性迁移 _migrate_target_simplified (zh-TW -> zh-CN, 带标记
只跑一次, 用户日后自己改回繁体不被打回) + 语音面板目标语言统一
改读 trans_target()。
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


def _app_with_cfg(sections):
    import importlib.util
    spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    app = mod.App.__new__(mod.App)
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read_dict(sections)
    app.cfg = cfg
    app.save_config = lambda: None
    return app


class MigrationTests(unittest.TestCase):
    def test_zh_tw_migrated_once(self):
        app = _app_with_cfg({"Snip": {"TransTarget": "zh-TW"}, "Translate": {"Target": "zh-TW"}})
        app._migrate_target_simplified()
        self.assertEqual(app.cfg.get("Snip", "TransTarget"), "zh-CN")
        self.assertEqual(app.cfg.get("Translate", "Target"), "zh-CN")
        self.assertEqual(app.cfg.get("Snip", "TgtSimplified179"), "1")

    def test_deliberate_choice_after_migration_sticks(self):
        app = _app_with_cfg({"Snip": {"TransTarget": "zh-TW", "TgtSimplified179": "1"}})
        app._migrate_target_simplified()
        self.assertEqual(app.cfg.get("Snip", "TransTarget"), "zh-TW")  # 已迁移过: 用户自己改的繁体不打回

    def test_other_targets_untouched(self):
        app = _app_with_cfg({"Snip": {"TransTarget": "ja"}})
        app._migrate_target_simplified()
        self.assertEqual(app.cfg.get("Snip", "TransTarget"), "ja")
        self.assertEqual(app.cfg.get("Snip", "TgtSimplified179"), "1")


class WiringTests(unittest.TestCase):
    def test_migration_called_at_startup(self):
        seg = ast.get_source_segment(SOURCE, _method("__init__"))
        self.assertIn("self._migrate_target_simplified()", seg)

    def test_voice_target_unified(self):
        seg = ast.get_source_segment(SOURCE, _method("_build_voice_panel"))
        self.assertIn("self._tgt_name(self.trans_target())", seg)
        self.assertNotIn('"Translate", "Target"', seg)


if __name__ == "__main__":
    unittest.main()
