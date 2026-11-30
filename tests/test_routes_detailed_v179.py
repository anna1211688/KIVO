"""v1.7.9 回归守卫: 任务分配按系统实际用到的 AI 功能详细分类 (用户要求)。

全量盘点后共 9 路: AI 助手/摘要与标题/看图翻译/标注栏 AI/智能回复/划词 AI/
文本翻译/语音转写/语音翻译。修掉的缺口: RouteVoice 有代码没界面行;
划词 AI 原先没传 route 只能跟随当前服务; 自动标题与长对话摘要原先混在
chat 里; 语音转写与语音翻译原先共用一路 (转写取配置改走 stt, 没单独
指定时 _ai_cfg_for 回落 voice, 老行为不变)。
"""
import ast
import configparser
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
METHODS = {n.name: n for n in APP.body if isinstance(n, ast.FunctionDef)}

ROUTE_KEYS = {"chat": "RouteChat", "vision": "RouteVision", "reply": "RouteReply",
              "text": "RouteText", "annotate": "RouteAnnotate", "voice": "RouteVoice",
              "stt": "RouteStt", "select": "RouteSelect", "summary": "RouteSummary"}


class RouteClassificationTests(unittest.TestCase):
    def test_route_map_complete(self):
        seg = ast.get_source_segment(SOURCE, next(
            n for n in APP.body if isinstance(n, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "_AI_ROUTES" for t in n.targets)))
        for key, rk in ROUTE_KEYS.items():
            self.assertIn(f'"{key}": "{rk}"', seg)

    def test_every_route_has_ui_row(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_build_ai_form"])
        for rk in ROUTE_KEYS.values():
            self.assertIn(f'("{rk}"', seg)

    def test_call_sites_use_their_routes(self):
        self.assertIn('route="select"', ast.get_source_segment(SOURCE, METHODS["_select_ai_run"])
                      if "_select_ai_run" in METHODS else SOURCE)
        seg = ast.get_source_segment(SOURCE, METHODS["_generate_chat_title"])
        self.assertIn('route="summary"', seg)
        seg = ast.get_source_segment(SOURCE, METHODS["_summarize_dropped"])
        self.assertIn('route="summary"', seg)

    def test_stt_sites_and_fallback(self):
        seg = ast.get_source_segment(SOURCE, METHODS["_voice_run"])
        self.assertIn('_ai_cfg_for("stt")', seg)
        seg = ast.get_source_segment(SOURCE, METHODS["_ai_cfg_for"])
        self.assertIn('route == "stt"', seg)
        self.assertIn('route = "voice"', seg)

    def test_ini_keys_both_languages(self):
        for fname in ("Chinese.ini", "English.ini"):
            cp = configparser.ConfigParser(interpolation=None)
            cp.read(ROOT / fname, encoding="utf-8-sig")
            keys = set(cp.defaults()) | {k for s in cp.sections() for k in cp[s]}
            for lk in ("ai_route_voice", "ai_route_stt", "ai_route_select", "ai_route_summary"):
                self.assertTrue(any(lk == k.lower() for k in keys), f"{fname} 缺 {lk}")


if __name__ == "__main__":
    unittest.main()
