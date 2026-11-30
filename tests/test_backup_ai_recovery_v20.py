"""Ensure backup archives include AI recovery copies without dropping legacy entries."""
import ast
import pathlib
import unittest
S=(pathlib.Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
T=ast.parse(S)
N=next(n for n in T.body if isinstance(n,ast.ClassDef) and n.name=="App")
A=next(n for n in N.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_BACKUP_FILES" for t in n.targets))
FILES=ast.literal_eval(A.value)
class BackupRecoveryGenerationTests(unittest.TestCase):
    def test_ai_primary_and_previous_generation_are_archived(self):
        for name in ("ai_chats.json","ai_chats.json.bak","ai_memory.json","ai_memory.json.bak","ai_projects.json","ai_projects.json.bak","ai_prompts.json","ai_prompts.json.bak"):
            self.assertIn(name,FILES)
    def test_existing_backup_contents_remain_included(self):
        for name in ("Config.ini","records.json","records.json.bak","phrases.json","phrases.json.bak"):
            self.assertIn(name,FILES)
if __name__=="__main__": unittest.main()
