"""v1.7.12: 密钥脱敏回归 (移植自 GPT 整改分支 test_redaction_v20 的检查项, 改用自构造夹具并补普通文本不误伤的对照)。
函数已迁移至 kivo.security, 直接导入做行为级断言, 断言项保持不变。"""
import unittest

from kivo.security import _redact_secrets as redact

DUMMY = "MyDummySecret0123456789"


class RedactionV1712Tests(unittest.TestCase):
    def test_bearer_token(self):
        out = redact("Authorization: Bearer " + DUMMY + "-._~+/abc==")
        self.assertNotIn(DUMMY, out)

    def test_query_key(self):
        out = redact("https://example.test/path?key=" + DUMMY + "&other=1")
        self.assertNotIn(DUMMY, out)

    def test_api_key_assignment(self):
        self.assertNotIn(DUMMY, redact("api_key=" + DUMMY))
        self.assertNotIn(DUMMY, redact('token: "' + DUMMY + '"'))

    def test_common_token_shapes(self):
        self.assertNotIn("Ab3dEf5h", redact("sk-" + "Ab3dEf5h" * 3))
        self.assertNotIn("SyDUMMYKEY0123456789", redact("AIza" + "SyDUMMYKEY0123456789abcd"))
        self.assertNotIn("AbCdEfGhIjKlMnOp", redact("ghp_" + "AbCdEfGhIjKlMnOp"))

    def test_current_key_fallback(self):
        self.assertNotIn("my-current-key-xyz", redact("failure my-current-key-xyz", "my-current-key-xyz"))

    def test_plain_text_untouched(self):
        self.assertEqual("hello world, nothing secret here.", redact("hello world, nothing secret here."))


if __name__ == "__main__":
    unittest.main()
