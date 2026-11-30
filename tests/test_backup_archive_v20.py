"""Source guards for backup archive metadata validation."""
import ast
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
APP=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="App")
IMPORT=next(n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name=="_import_backup")
TEXT=ast.get_source_segment(SOURCE,IMPORT)
class BackupArchiveGuards(unittest.TestCase):
    def test_archive_entry_count_is_bounded(self):
        self.assertIn("z.infolist()",TEXT)
        self.assertIn("len(archive_entries) > 2000",TEXT)
    def test_duplicate_archive_names_rejected(self):
        self.assertIn("len(archive_names) != len(set(archive_names))",TEXT)
        self.assertIn("duplicate entries in backup",TEXT)
if __name__=="__main__": unittest.main()
