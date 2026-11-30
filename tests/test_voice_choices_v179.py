"""v1.7.9 回归守卫: 转写模型选择列表与 AI 助手顶栏同款 (用户要求)。

候选 = 全部已配 Key 服务商的模型档案「服务商 · 模型」标签 + 当前转写
服务商的 ASR 裸名候选; 点选标签即把转写分工 (RouteStt) 切到那家那模型
并存 VoiceModel; 实际发送的模型名经 _voice_model_effective 还原,
不会把标签文本当模型名发出去。
"""
import ast
import configparser
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
METHODS = {n.name: n for n in APP.body if isinstance(n, ast.FunctionDef)}


def _load_app_class():
    spec = importlib.util.spec_from_file_location("kivo_main_vc", ROOT / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.App


class _Var:
    def __init__(self, v=""): self._v = v
    def get(self): return self._v
    def set(self, v): self._v = v


class VoiceChoicesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.App = _load_app_class()

    def _app(self):
        app = self.App.__new__(self.App)
        cfg = configparser.ConfigParser(interpolation=None)
        cfg.read_dict({"AI": {
            "Service": "zhipu", "ZhipuKey": "k1", "ZhipuModel": "glm-4v-flash",
            "ZhipuBase": "https://open.bigmodel.cn/api/paas/v4",
            "SiliconflowKey": "k2", "SiliconflowModel": "Qwen/Qwen2.5-VL",
            "SiliconflowBase": "https://api.siliconflow.cn/v1",
            "ModelProfiles": json.dumps({
                "zhipu": [{"model": "glm-4v-flash", "enabled": True},
                          {"model": "glm-asr-2512", "enabled": True}],
                "siliconflow": [{"model": "Qwen/Qwen2.5-VL", "enabled": True}]}),
            "VoiceModel": "glm-asr-2512"}})
        app.cfg = cfg
        app.lang = "Chinese"  # 真机 __init__ 里 _load_lang 必设; 桩上缺它会掉进 Tk __getattr__ 递归
        app.save_config = lambda: None
        app._voice_model_var = _Var("glm-asr-2512")
        return app

    def test_choices_include_profile_labels_and_bare_asr(self):
        app = self._app()
        values, mp = app._voice_model_choices()
        zhipu_asr = "%s · glm-asr-2512" % app._ai_preset_name("zhipu")
        self.assertIn(zhipu_asr, values)
        self.assertEqual(mp[zhipu_asr], ("zhipu", "glm-asr-2512"))
        self.assertIn("glm-asr-2512", values)  # 裸名候选也在 (当前转写服务是智谱)

    def test_picked_label_switches_route_and_model(self):
        app = self._app()
        values, mp = app._voice_model_choices()
        app._voice_model_map = mp
        label = "%s · Qwen/Qwen2.5-VL" % app._ai_preset_name("siliconflow")
        app._voice_model_var.set(label)
        app._voice_model_picked()
        self.assertEqual(app.cfg.get("AI", "RouteStt"), "siliconflow")
        self.assertEqual(app.cfg.get("AI", "RouteSttModel"), "Qwen/Qwen2.5-VL")
        self.assertEqual(app.cfg.get("AI", "VoiceModel"), "Qwen/Qwen2.5-VL")
        self.assertEqual(app._voice_model_effective(), "Qwen/Qwen2.5-VL")  # 发出去的是模型名不是标签

    def test_bare_name_still_works(self):
        app = self._app()
        app._voice_model_map = {}
        app._voice_model_var.set("whisper-1")
        self.assertEqual(app._voice_model_effective(), "whisper-1")
        app._voice_model_picked()  # 裸名点选不改分工
        self.assertEqual(app.cfg.get("AI", "RouteStt", fallback=""), "")

    def test_wiring(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_build_voice_panel"])
        self.assertIn('bind("<<ComboboxSelected>>", lambda e: self._voice_model_picked())', seg)
        seg = ast.get_source_segment(SOURCE, METHODS["_voice_start"])
        self.assertIn("self._voice_save_stt_model(self._voice_model_effective())", seg)


if __name__ == "__main__":
    unittest.main()
