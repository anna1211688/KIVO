"""kivo.security 脱敏函数测试。

main.py 已切换为 ``from kivo.security import _redact_secrets``，本测试：
1. 行为测试：直接对 kivo.security._redact_secrets 做输入输出断言，
   覆盖原 test_redaction_v1712 / test_p2_fixes 的全部脱敏场景；
2. 接线测试：验证 main 模块内的 _redact_secrets 与 kivo.security 是同一函数对象，
   确认 main.py 正确导入、调用路径不变。
"""
import unittest

from kivo.security import _redact_secrets, _redact_ai_detail

DUMMY = "MyDummySecret0123456789"

# 行为样本（含各类密钥形状、普通文本、空值、中英文）
SAMPLES = [
    "Authorization: Bearer " + DUMMY + "-._~+/abc==",
    "https://example.test/path?key=" + DUMMY + "&other=1",
    "api_key=" + DUMMY,
    'token: "' + DUMMY + '"',
    "secret: " + DUMMY,
    "sign='" + DUMMY + "'",
    "sk-" + "Ab3dEf5h" * 3,
    "AIza" + "SyDUMMYKEY0123456789abcd",
    "ghp_" + "AbCdEfGhIjKlMnOp",
    "failure my-current-key-xyz",
    "hello world, nothing secret here.",
    "普通中文文本，不含任何密钥信息",
    "",
    None,
    "混合 text API-Key: " + DUMMY + " 结尾",
]


class RedactBehaviorTests(unittest.TestCase):
    def test_bearer_token(self):
        self.assertNotIn(DUMMY, _redact_secrets("Authorization: Bearer " + DUMMY + "-._~+/abc=="))

    def test_query_key(self):
        self.assertNotIn(DUMMY, _redact_secrets("https://example.test/path?key=" + DUMMY + "&other=1"))

    def test_api_key_assignment(self):
        self.assertNotIn(DUMMY, _redact_secrets("api_key=" + DUMMY))
        self.assertNotIn(DUMMY, _redact_secrets('token: "' + DUMMY + '"'))

    def test_common_token_shapes(self):
        self.assertNotIn("Ab3dEf5h", _redact_secrets("sk-" + "Ab3dEf5h" * 3))
        self.assertNotIn("SyDUMMYKEY0123456789", _redact_secrets("AIza" + "SyDUMMYKEY0123456789abcd"))
        self.assertNotIn("AbCdEfGhIjKlMnOp", _redact_secrets("ghp_" + "AbCdEfGhIjKlMnOp"))

    def test_current_key_fallback(self):
        self.assertNotIn("my-current-key-xyz",
                         _redact_secrets("failure my-current-key-xyz", "my-current-key-xyz"))

    def test_plain_text_untouched(self):
        self.assertEqual("hello world, nothing secret here.",
                         _redact_secrets("hello world, nothing secret here."))

    def test_none_and_empty(self):
        self.assertEqual("", _redact_secrets(None))
        self.assertEqual("", _redact_secrets(""))

    def test_all_samples_return_str(self):
        for sample in SAMPLES:
            self.assertIsInstance(_redact_secrets(sample), str)
            self.assertIsInstance(_redact_secrets(sample, DUMMY), str)


class RedactAIDetailTests(unittest.TestCase):
    CASES = [
        ('Bearer KEYVAL1', 'KEYVAL1'),
        ('{"api_key": "KEYVAL2"}', 'KEYVAL2'),
        ('{"error": "bad key sk-plain777 in request"}', 'sk-plain777'),
        ('x-api-key: KEYVAL4', 'KEYVAL4'),
        ('GET https://h/v1?key=AIzaSyD1234567890x failed', 'AIzaSyD1234567890x'),
        ('Authorization: Bearer KEYVAL6 rest', 'KEYVAL6'),
        ('token=KEYVAL7&other=1', 'KEYVAL7'),
        ('access_token: KEYVAL8', 'KEYVAL8'),
    ]

    def test_blocks_known_leak_shapes(self):
        for raw, leaked in self.CASES:
            self.assertNotIn(leaked, _redact_ai_detail(raw, "mine"), raw)

    def test_plain_error_untouched(self):
        plain = '{"error": {"code": 1210, "message": "max_tokens=1024 exceeded"}}'
        self.assertEqual(_redact_ai_detail(plain, "mine"), plain)

    def test_none_and_empty(self):
        self.assertEqual("", _redact_ai_detail(None))
        self.assertEqual("", _redact_ai_detail(""))


class MainWiringTests(unittest.TestCase):
    def test_main_uses_kivo_implementation(self):
        import main
        # main 命名空间中的脱敏函数必须就是 kivo.security 的同一函数对象
        self.assertIs(main._redact_secrets, _redact_secrets)
        self.assertIs(main._redact_ai_detail, _redact_ai_detail)

    def test_main_redaction_still_works(self):
        import main
        self.assertIn("Bearer ***",
                      main._redact_secrets("Authorization: Bearer abcdef123456"))


if __name__ == "__main__":
    unittest.main()
