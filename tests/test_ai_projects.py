"""v1.7.4 回归守卫: AI 项目 (仿 GPT/豆包) —— 分组/指令/数据源/记忆模式/连删。

数据层用 stub 真跑: 消毒、系统文本拼接 (含资料封顶)、删项目连删对话、
对话->项目解析; 接线 (注入点/侧边栏/备份清单) 用 AST 静态检查。
"""
import ast
import copy
import json
import os
import pathlib
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _fn(name, tree=APP):
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)


def _exec_fns(names, extra_ns=None):
    ns = {"json": json, "os": os, "time": time}
    if extra_ns:
        ns.update(extra_ns)
    body = []
    for name in names:
        node = copy.deepcopy(_fn(name))
        node.decorator_list = []
        body.append(node)
    exec(compile(ast.Module(body=body, type_ignores=[]), "<proj>", "exec"), ns)
    return ns


class SanitizeTests(unittest.TestCase):
    def setUp(self):
        self.san = _exec_fns(["_sanitize_ai_project"])["_sanitize_ai_project"]

    def test_valid_roundtrip(self):
        p = self.san({"id": 7, "name": " 高情商聊天 ", "instructions": "简短", "memory": "isolated",
                      "pin": 1, "updated": 5, "sources": [{"name": "a.txt", "text": "内容"}]})
        self.assertEqual(p["name"], "高情商聊天")
        self.assertEqual(p["memory"], "isolated")
        self.assertEqual(p["sources"], [{"name": "a.txt", "text": "内容"}])

    def test_bad_entries_dropped(self):
        self.assertIsNone(self.san({"name": "x"}))
        self.assertIsNone(self.san({"id": "7", "name": "x"}))
        self.assertIsNone(self.san({"id": 7, "name": "  "}))
        self.assertIsNone(self.san("nope"))

    def test_caps_and_coercion(self):
        p = self.san({"id": 1, "name": "n", "memory": "weird", "instructions": "x" * 20000,
                      "sources": [{"name": "s", "text": "y" * 40000}] * 30})
        self.assertEqual(p["memory"], "default")
        self.assertEqual(len(p["instructions"]), 10000)
        self.assertEqual(len(p["sources"]), 20)
        self.assertEqual(len(p["sources"][0]["text"]), 30000)


class _Stub:
    def t(self, key, default=""):
        return default


class SystemTextTests(unittest.TestCase):
    def setUp(self):
        ns = _exec_fns(["_project_system_text"])
        self.stub = _Stub()
        self.stub._project_system_text = ns["_project_system_text"].__get__(self.stub)

    def test_empty(self):
        self.assertEqual(self.stub._project_system_text(None), "")
        self.assertEqual(self.stub._project_system_text({"name": "P", "instructions": "", "sources": []}), "")

    def test_instructions_and_sources(self):
        out = self.stub._project_system_text(
            {"name": "高情商聊天", "instructions": "用西班牙语回答",
             "sources": [{"name": "手册.txt", "text": "背景资料"}]})
        self.assertIn("【项目「高情商聊天」指令】\n用西班牙语回答", out)
        self.assertIn("【资料: 手册.txt】\n背景资料", out)
        self.assertLess(out.index("指令"), out.index("资料"))

    def test_sources_total_capped(self):
        big = {"name": "P", "instructions": "",
               "sources": [{"name": "a", "text": "x" * 20000}, {"name": "b", "text": "y" * 20000}]}
        out = self.stub._project_system_text(big)
        self.assertLessEqual(len(out), 24000 + 200)


class CascadeAndResolveTests(unittest.TestCase):
    def setUp(self):
        ns = _exec_fns(["_ensure_ai_projects", "_ai_project_by_id", "_delete_ai_project", "_project_for_chat"],
                       {"_atomic_write": lambda *a, **k: None})
        stub = _Stub()
        stub._ai_projects = [{"id": 1, "name": "P1"}, {"id": 2, "name": "P2"}]
        stub._ai_chats = [{"id": 10, "project_id": 1}, {"id": 11, "project_id": 1},
                          {"id": 12, "project_id": None}, {"id": 13, "project_id": 2}]
        stub._ai_chat_project_id = None
        stub._store_ai_projects = lambda: None
        stub._store_ai_chats = lambda *a, **k: None
        for name in ("_ensure_ai_projects", "_ai_project_by_id", "_delete_ai_project", "_project_for_chat"):
            setattr(stub, name, ns[name].__get__(stub))
        self.stub = stub

    def test_delete_cascades_to_chats(self):
        doomed = self.stub._delete_ai_project(1)
        self.assertEqual(sorted(doomed), [10, 11])
        self.assertEqual([c["id"] for c in self.stub._ai_chats], [12, 13])
        self.assertEqual([p["id"] for p in self.stub._ai_projects], [2])

    def test_project_for_chat(self):
        self.assertEqual(self.stub._project_for_chat(13)["name"], "P2")
        self.assertIsNone(self.stub._project_for_chat(12))
        self.stub._ai_chat_project_id = 2
        self.assertEqual(self.stub._project_for_chat(None)["name"], "P2")
        self.stub._ai_chat_project_id = 999
        self.assertIsNone(self.stub._project_for_chat(None))


class LoaderTests(unittest.TestCase):
    def test_load_sanitizes_and_sorts(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ai_projects.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump([{"id": 2, "name": "B", "updated": 100},
                           {"id": 1, "name": "A", "pin": 1, "updated": 1},
                           {"bad": True}], f, ensure_ascii=False)
            ns = _exec_fns(["_sanitize_ai_project", "_load_ai_projects"], {"AI_PROJECTS_PATH": path})
            stub = _Stub()
            stub._sanitize_ai_project = staticmethod(ns["_sanitize_ai_project"])
            out = ns["_load_ai_projects"].__get__(stub)()
            self.assertEqual([p["name"] for p in out], ["A", "B"])


class WiringTests(unittest.TestCase):
    def test_request_injects_project_and_gates_memory(self):
        seg = ast.get_source_segment(SOURCE, _fn("_build_ai_panel"))
        self.assertIn("_project_for_chat(cid_ref)", seg)
        self.assertIn("_project_system_text(proj)", seg)
        self.assertIn('proj.get("memory") == "isolated"', seg)

    def test_sidebar_wiring(self):
        seg = ast.get_source_segment(SOURCE, _fn("_build_ai_panel"))
        for needle in ("refresh_projects", "render_sources", "enter_project", "popup_project_menu",
                       "proj_move_to", "_ai_project_view", "_ai_project_tab"):
            self.assertIn(needle, seg)

    def test_persistence_wiring(self):
        self.assertIn('"project_id": getattr(self, "_ai_chat_project_id", None)',
                      ast.get_source_segment(SOURCE, _fn("_persist_chat")))
        self.assertIn('"project_id": pid if isinstance(pid, int) else None',
                      ast.get_source_segment(SOURCE, _fn("_load_ai_chats")))
        self.assertIn('"ai_projects.json"', SOURCE)


if __name__ == "__main__":
    unittest.main()
