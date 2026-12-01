"""v1.7.5 回归守卫: 语音转写自动转码 (用户真机反馈: 智谱 1214 拒 ogg)。

根因: 智谱 GLM-ASR 只收 wav/mp3 且单次 ≤30 秒; KIVO 改为上传前按服务商
约束用自带 ffmpeg 转 mp3 并切片逐段转写。无约束的服务商 (OpenAI 兼容)
必须保持原样直传 (旧行为有 test_source_safety 的用例钉着, 这里再钉一遍)。
"""
import ast
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")
FFMPEG = shutil.which("ffmpeg")
ZHIPU = {"base": "https://open.bigmodel.cn/api/paas/v4", "key": "k"}


def _consts():
    out = {}
    for node in APP.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in (
                        "_VOICE_MIME", "_VOICE_MAX_SIZE", "_VOICE_STT_DEFAULT", "_VOICE_STT_ZHIPU",
                        "_VOICE_CHUNK_SECS", "_VOICE_MAX_CHUNKS", "_TRANS_TARGETS"):
                    out[t.id] = eval(compile(ast.Expression(node.value), "<x>", "eval"))
    return out


def _stub(opener=None):
    ns = {"os": os, "re": re, "json": json, "time": time,
          "_redact_ai_detail": lambda d, s="": d}
    if opener is not None:
        ns["_open_url"] = opener
    wanted = ("_voice_resolve_mime", "_safe_voice_filename", "_encode_multipart",
              "_voice_limits", "_ffmpeg_exe", "_ffmpeg_duration_text",
              "_voice_probe_seconds", "_voice_prepare",
              "_voice_transcribe", "_voice_transcribe_one", "_http_base",
              "_voice_send_model",  # v1.7.9 审查整改: 转写模型跟随分工, _voice_transcribe_one 新增此依赖
              "_voice_resolve_model", "_voice_error_hint", "_voice_check_stt_model")  # v1.7.8: 1211 修复新增两方法; v1.7.20: 转写模型体检
    kinds = {}
    for name in wanted:
        node = next(n for n in APP.body
                    if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(ast.get_source_segment(SOURCE, node), ns)
        decs = [d.func.id if isinstance(d, ast.Call) else d.id
                for d in node.decorator_list if isinstance(d, (ast.Name, ast.Call))]
        kinds[name] = ("staticmethod" if "staticmethod" in decs else
                       "classmethod" if "classmethod" in decs else "method")
    consts = _consts()

    class Stub:
        _VOICE_MIME = consts["_VOICE_MIME"]
        _VOICE_MAX_SIZE = consts["_VOICE_MAX_SIZE"]
        _VOICE_STT_DEFAULT = consts["_VOICE_STT_DEFAULT"]
        _VOICE_STT_ZHIPU = consts["_VOICE_STT_ZHIPU"]
        _VOICE_CHUNK_SECS = consts["_VOICE_CHUNK_SECS"]
        _VOICE_MAX_CHUNKS = consts["_VOICE_MAX_CHUNKS"]
        _TRANS_TARGETS = consts["_TRANS_TARGETS"]

        def _voice_stt_model(self):
            return "whisper-1"

    for nm in wanted:
        fn = ns[nm]
        if kinds[nm] == "staticmethod":
            setattr(Stub, nm, staticmethod(fn))
        elif kinds[nm] == "classmethod":
            setattr(Stub, nm, classmethod(fn))
        else:
            setattr(Stub, nm, fn)
    return Stub()


class _Resp:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        return self.payload


def _recorder(text="你好"):
    reqs = []

    def opener(req, timeout=None):
        reqs.append(req)
        return _Resp(json.dumps({"text": text}).encode("utf-8"))

    opener.reqs = reqs
    return opener


class VoiceConvertTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _gen(self, name, secs):
        p = os.path.join(self.dir, name)
        cmd = [FFMPEG, "-y", "-v", "error", "-f", "lavfi",
               "-i", "sine=frequency=440:duration=%s" % secs]
        if name.endswith(".ogg"):
            cmd += ["-c:a", "libopus"]
        cmd.append(p)
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
        return p

    def test_limits(self):
        stub = _stub()
        ok, secs = stub._voice_limits(ZHIPU)
        self.assertEqual(ok, frozenset((".wav", ".mp3")))
        self.assertEqual(secs, 30)
        ok2, secs2 = stub._voice_limits({"base": "https://api.z.ai/api/paas/v4"})
        self.assertEqual(secs2, 30)
        self.assertEqual(stub._voice_limits({"base": "https://api.openai.com/v1"}),
                         (None, None))
        self.assertEqual(stub._voice_limits({}), (None, None))
        self.assertEqual(stub._voice_limits(None), (None, None))

    def test_duration_parse(self):
        f = _stub()._ffmpeg_duration_text
        self.assertAlmostEqual(f("  Duration: 01:02:03.50, start: 0.0"), 3723.5)
        self.assertAlmostEqual(f("Duration: 00:00:28.00"), 28.0)
        self.assertIsNone(f("Duration: N/A"))
        self.assertIsNone(f(""))
        self.assertIsNone(f(None))

    def test_prepare_passthrough_other_provider(self):
        p = os.path.join(self.dir, "a.ogg")
        pathlib.Path(p).write_bytes(b"0" * 16)
        paths, tmp = _stub()._voice_prepare(p, {"base": "https://api.openai.com/v1"}, ".ogg")
        self.assertEqual(paths, [p])
        self.assertIsNone(tmp)

    def test_transcribe_other_provider_direct(self):
        p = os.path.join(self.dir, "msg.ogg")
        pathlib.Path(p).write_bytes(b"0" * 16)
        opener = _recorder()
        out = _stub(opener=opener)._voice_transcribe(
            p, {"base": "https://api.openai.com/v1", "key": "k"})
        self.assertEqual(out, "你好")
        self.assertEqual(len(opener.reqs), 1)
        self.assertIn(b'filename="msg.ogg"', opener.reqs[0].data)
        self.assertIn(b"audio/ogg", opener.reqs[0].data)

    def test_prepare_zhipu_no_ffmpeg_raises(self):
        stub = _stub()
        type(stub)._ffmpeg_cache = ""  # _ffmpeg_exe 是 classmethod, 缓存钉在类上
        p = os.path.join(self.dir, "a.ogg")
        pathlib.Path(p).write_bytes(b"0" * 16)
        with self.assertRaises(RuntimeError) as cm:
            stub._voice_prepare(p, ZHIPU, ".ogg")
        self.assertIn("ffmpeg", str(cm.exception))

    @unittest.skipUnless(FFMPEG, "本机没有 ffmpeg, 跳过真转码用例")
    def test_prepare_zhipu_short_mp3_passthrough(self):
        p = self._gen("short.mp3", 2)
        paths, tmp = _stub()._voice_prepare(p, ZHIPU, ".mp3")
        self.assertEqual(paths, [p])
        self.assertIsNone(tmp)

    @unittest.skipUnless(FFMPEG, "本机没有 ffmpeg, 跳过真转码用例")
    def test_transcribe_zhipu_ogg_converts(self):
        p = self._gen("voice.ogg", 2)
        opener = _recorder()
        out = _stub(opener=opener)._voice_transcribe(p, ZHIPU)
        self.assertEqual(out, "你好")
        self.assertEqual(len(opener.reqs), 1)
        req = opener.reqs[0]
        self.assertEqual(req.full_url,
                         "https://open.bigmodel.cn/api/paas/v4/audio/transcriptions")
        self.assertIn(b'filename="part000.mp3"', req.data)
        self.assertIn(b"audio/mpeg", req.data)

    @unittest.skipUnless(FFMPEG, "本机没有 ffmpeg, 跳过真转码用例")
    def test_transcribe_zhipu_long_ogg_chunks(self):
        p = self._gen("long.ogg", 65)
        opener = _recorder()
        out = _stub(opener=opener)._voice_transcribe(p, ZHIPU)
        self.assertEqual(len(opener.reqs), 3)  # 28 + 28 + 9 秒
        self.assertEqual(out, "你好" * 3)  # 中文拼接不加空格

    def test_wiring(self):
        self.assertIn("def _voice_prepare", SOURCE)
        self.assertIn("libmp3lame", SOURCE)
        self.assertIn("_MEIPASS", SOURCE)
        self.assertIn("self._voice_prepare(path, cfg, ext)", SOURCE)


if __name__ == "__main__":
    unittest.main()
