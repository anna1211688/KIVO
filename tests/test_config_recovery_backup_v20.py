"""Check that both the active INI and its recovery generation travel in backups."""
import ast
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
APP=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="App")
FILES=ast.literal_eval(next(n.value for n in APP.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_BACKUP_FILES" for t in n.targets)))
IMPORT=next(n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name=="_import_backup")
IMPORT_TEXT=ast.get_source_segment(SOURCE,IMPORT)
class ConfigRecoveryBackupTests(unittest.TestCase):
    def test_config_recovery_file_is_included(self):
        self.assertIn("Config.ini",FILES)
        self.assertIn("Config.ini.bak",FILES)
    def test_both_ini_files_are_validated_before_import(self):
        self.assertIn('if name in ("Config.ini", "Config.ini.bak")',IMPORT_TEXT)
        self.assertIn('raise ValueError("bad Config.ini in backup")',IMPORT_TEXT)
if __name__=="__main__": unittest.main()
