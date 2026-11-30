"""Regression guards for bounded prompt-library and AI-project reads."""
import pathlib
import unittest
S=(pathlib.Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
def block(start,end):
    a=S.index(start); b=S.index(end,a); return S[a:b]
class AILocalJsonReadLimits(unittest.TestCase):
    def test_prompt_library_primary_and_backup_are_bounded(self):
        b=block("    def _load_prompt_library(self):","    def _save_prompt_library(self, items):")
        self.assertIn("max_file_bytes = 2 * 1024 * 1024",b)
        self.assertIn("raw = f.read(max_file_bytes + 1)",b)
        self.assertIn("AI_PROMPTS_PATH + \".bak\"",b)
        self.assertIn("data[:100]",b)
    def test_ai_projects_keep_20_mib_cap_and_read_limit(self):
        b=block("    def _load_ai_projects(self):","    def _store_ai_projects(self):")
        self.assertIn("max_file_bytes = 20 * 1024 * 1024",b)
        self.assertIn("raw = f.read(max_file_bytes + 1)",b)
        self.assertIn("AI_PROJECTS_PATH + \".bak\"",b)
        self.assertIn("data[:50]",b)
if __name__=="__main__": unittest.main()
