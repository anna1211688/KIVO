"""Regression guards for backup restore rollback snapshot safety."""
import ast
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
APP=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="App")
METHOD=next(n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name=="_import_backup")
TEXT=ast.get_source_segment(SOURCE,METHOD)
class BackupSnapshotSafety(unittest.TestCase):
    def test_snapshot_read_failure_aborts_before_staging(self):
        self.assertIn('raise RuntimeError("unable to snapshot existing backup target: " + name) from exc',TEXT)
        self.assertLess(TEXT.index("old_snapshot = {}"),TEXT.index("raise RuntimeError("))
        self.assertLess(TEXT.index("raise RuntimeError("),TEXT.index("staged = []"))
    def test_missing_file_remains_distinct_from_read_error(self):
        self.assertIn("else: old_snapshot[name] = None",TEXT)
        self.assertNotIn("except Exception: old_snapshot[name] = None",TEXT)
if __name__=="__main__": unittest.main()
