"""v1.7.5 回归守卫: F4 切语言失败修复 — translate_text_to 加 AI 兜底。

真机根因: 浮动条/结果窗切目标语言只走免费通道 (Google 免费接口 +
MyMemory), 两家同时限流/不通就整段失败, 而用户配好的 AI 通道闲置。
修复: 免费通道全灭时复用 _ai_text_translate 兜底一次; 「启用AI翻译」
关着时绝不调 AI; 已 AI 优先的调用方传 ai_fallback=False 防重复调用。
"""
import ast
import collections
import json
import os
import pathlib
import re
import threading
import time
import unittest
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


class _FakeCfg:
    def __init__(self, data):
        self._d = data

    def get(self, section, key, fallback=None):
        return self._d.get(section, {}).get(key, fallback)


class _Resp:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return self.payload


def _stub(opener, tt_use_ai="1"):
    """exec translate_text_to 及其真实依赖 (缓存/熔断), AI 通道换成可控假实现。"""
    ns = {"os": os, "re": re, "json": json, "time": time,
          "_TRANS_CACHE": collections.OrderedDict(),
          "_TRANS_CACHE_LOCK": threading.Lock(), "_TRANS_CACHE_MAX": 256,
          "_open_url_loose": opener}
    wanted = ("_TRANS_TARGETS",)
    for node in APP.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "_TRANS_TARGETS" for t in node.targets):
            ns["_TRANS_TARGETS"] = eval(compile(ast.Expression(node.value), "<x>", "eval"))
    kinds = {}
    for name in ("translate_text_to", "_trans_cache_get", "_trans_cache_put",
                 "_trans_alive", "_trans_mark", "_tgt_name"):
        node = next(n for n in APP.body if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(ast.get_source_segment(SOURCE, node), ns)
        decs = [d.func.id if isinstance(d, ast.Call) else d.id
                for d in node.decorator_list if isinstance(d, (ast.Name, ast.Call))]
        kinds[name] = ("staticmethod" if "staticmethod" in decs else
                       "classmethod" if "classmethod" in decs else "method")

    class Stub:
        _TRANS_GROUP_CHARS = 450
        _TRANS_BUDGET = 7.0
        cfg = _FakeCfg({"Translate": {"TTUseAI": tt_use_ai}})
        ai_calls = []
        ai_result = "晚安，你吃晚飯了嗎？"

        def _trans_cfg(self):
            return {"service": ""}

        def _ai_text_translate(self, text, target, source=None):
            self.ai_calls.append((text, target, source))
            return self.ai_result

    for nm, kind in kinds.items():
        fn = ns[nm]
        if kind == "staticmethod":
            setattr(Stub, nm, staticmethod(fn))
        elif kind == "classmethod":
            setattr(Stub, nm, classmethod(fn))
        else:
            setattr(Stub, nm, fn)
    Stub._TRANS_TARGETS = ns["_TRANS_TARGETS"]
    return Stub()


def _dead_opener(req, timeout=None):
    raise OSError("network unreachable")


def _google_opener_factory(counter):
    def opener(req, timeout=None):
        counter.append(req.full_url)
        if "googleapis" in req.full_url:
            payload = json.dumps([[["Good evening", "晚上好", None, None, 1]], None, "zh-CN"]).encode("utf-8")
        else:  # MyMemory 形状不同: responseData 为空 -> 软失败, 不挡 Google
            payload = json.dumps({"responseData": {"translatedText": ""}}).encode("utf-8")
        return _Resp(payload)
    return opener


TEXT = "晚上好，你吃晚饭了吗？"


class TransAiFallbackTests(unittest.TestCase):
    def test_ai_fallback_when_free_channels_dead(self):
        stub = _stub(_dead_opener)
        out = stub.translate_text_to(TEXT, "zh-TW")
        self.assertEqual(out, "晚安，你吃晚飯了嗎？")
        self.assertEqual(len(stub.ai_calls), 1)
        self.assertEqual(stub.ai_calls[0][1], "zh-TW")

    def test_ai_fallback_result_cached(self):
        calls = []

        def opener(req, timeout=None):
            calls.append(1)
            raise OSError("down")

        stub = _stub(opener)
        first = stub.translate_text_to(TEXT, "zh-TW")
        n_calls, n_ai = len(calls), len(stub.ai_calls)
        second = stub.translate_text_to(TEXT, "zh-TW")
        self.assertEqual(first, second)
        self.assertEqual(len(calls), n_calls)  # 第二次走缓存, 不再打通道
        self.assertEqual(len(stub.ai_calls), n_ai)

    def test_no_ai_when_toggle_off(self):
        stub = _stub(_dead_opener, tt_use_ai="0")
        self.assertIsNone(stub.translate_text_to(TEXT, "zh-TW"))
        self.assertEqual(stub.ai_calls, [])

    def test_no_ai_when_fallback_disabled(self):
        stub = _stub(_dead_opener)
        self.assertIsNone(stub.translate_text_to(TEXT, "zh-TW", ai_fallback=False))
        self.assertEqual(stub.ai_calls, [])

    def test_no_ai_when_ai_returns_none(self):
        stub = _stub(_dead_opener)
        stub.ai_result = None
        self.assertIsNone(stub.translate_text_to(TEXT, "zh-TW"))
        self.assertEqual(len(stub.ai_calls), 1)  # 试过了, 没结果就老实失败

    def test_free_channel_success_skips_ai(self):
        counter = []
        stub = _stub(_google_opener_factory(counter))
        out = stub.translate_text_to(TEXT, "en")
        self.assertEqual(out, "Good evening")
        self.assertEqual(stub.ai_calls, [])

    def test_wiring(self):
        self.assertIn("def translate_text_to(self, text, target, source=None, budget=None, ai_fallback=True)", SOURCE)
        self.assertIn("self._ai_text_translate(text, target, source)", SOURCE)
        # 已 AI 优先的调用点必须关兜底防重复: 面板/F10/F11/自检共 5 处
        self.assertGreaterEqual(SOURCE.count("ai_fallback=False"), 5)


if __name__ == "__main__":
    unittest.main()
