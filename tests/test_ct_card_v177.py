"""v1.7.7 回归守卫: 复制即译小卡升级 (用户追加要求)。

卡对齐截图翻译: ①语言行 (源=自动检测+13 种可自选, 目标可改, 改选即重译)
②「复制双语」改「复制原文」③加「AI 智能回复」按钮 (复制的是文字, 走文本
通道 + 用户自定义三风格, 候选渲染与截图版同款)。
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


class TextReplyPromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("kivo_main", ROOT / "main.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cls.App = mod.App

    def test_defaults_and_text_included(self):
        p = self.App._reply_text_prompt_for_styles("", "", "", "你好, 在吗")
        for d in ("自然口语", "礼貌稳妥", "简短干练"):
            self.assertIn(d, p)
        self.assertIn("你好, 在吗", p)

    def test_custom_style_replaces(self):
        p = self.App._reply_text_prompt_for_styles("高冷简短", "", "", "在吗")
        self.assertIn("高冷简短", p)
        self.assertNotIn("自然口语", p)
        self.assertIn("礼貌稳妥", p)  # 没改的仍是默认


class CardUpgradeTests(unittest.TestCase):
    def test_language_row_and_retranslate(self):
        seg = ast.get_source_segment(SOURCE, _method("_show_copy_trans_card"))
        self.assertIn("self._ct_src_var", seg)
        self.assertIn("self._ct_tgt_var", seg)
        self.assertIn('self.t("tr_auto", "自动检测")', seg)
        self.assertIn("self._ct_translate()", seg)  # 改选即重译
        seg = ast.get_source_segment(SOURCE, _method("_ct_translate"))
        self.assertIn("source=source", seg)
        self.assertIn("self._ai_text_translate(text, target, source)", seg)
        seg = ast.get_source_segment(SOURCE, _method("_copy_trans_start"))
        self.assertIn("self._ct_translate()", seg)

    def test_copy_orig_replaces_bilingual(self):
        seg = ast.get_source_segment(SOURCE, _method("_show_copy_trans_card"))
        self.assertIn('self.t("tr_copy_orig", "复制原文")', seg)
        self.assertNotIn("tt_copy_both", seg)  # 卡上不再有复制双语 (文本面板的保留)

    def test_ai_reply_button_and_flow(self):
        seg = ast.get_source_segment(SOURCE, _method("_show_copy_trans_card"))
        self.assertIn('self.t("tr_ai_btn", "AI 智能回复")', seg)
        self.assertIn("command=self._ct_ai_reply", seg)
        self.assertIn("_ct_keep", seg)  # 点了智能回复取消自动关卡
        seg = ast.get_source_segment(SOURCE, _method("_ct_ai_reply"))
        self.assertIn('self._ai_ready("reply")', seg)
        self.assertIn("self._reply_text_prompt(text)", seg)
        self.assertIn('route="reply"', seg)
        self.assertIn("self._parse_replies(res)", seg)


if __name__ == "__main__":
    unittest.main()
