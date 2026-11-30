"""Protect runtime user data from accidental commits while keeping default config tracked."""
import pathlib
import subprocess
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
IGNORE=(ROOT/".gitignore").read_text(encoding="utf-8")
class RuntimeDataIgnoreTests(unittest.TestCase):
    def test_personal_data_and_secrets_are_ignored(self):
        for pattern in ("Config.ini.bak","phrases.json","ai_chats.json","ai_memory.json","ai_projects.json","ai_prompts.json","ai_chat_images/","dl_cookies.txt","crash.log","*.tmp","kivo_pre_import_*.zip"):
            self.assertIn(pattern,IGNORE)
    def test_default_config_template_remains_tracked(self):
        self.assertNotIn("Config.ini", [line.strip() for line in IGNORE.splitlines()])
        if not (ROOT/".git").exists(): self.skipTest("snapshot copy without .git; git tracked-check runs in CI checkout")
        result=subprocess.run(["git","ls-files","--error-unmatch","Config.ini"],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0)
if __name__=="__main__": unittest.main()
