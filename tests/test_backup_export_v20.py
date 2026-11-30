"""Source guards ensuring exported backups satisfy restore size limits."""
import ast
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
APP=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="App")
EXPORT=next(n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name=="_export_backup")
TEXT=ast.get_source_segment(SOURCE,EXPORT)
class BackupExportGuards(unittest.TestCase):
    def test_regular_backup_files_share_restore_limit(self):
        self.assertIn("64 * 1024 * 1024",TEXT)
        self.assertIn("backup source file too large",TEXT)
    def test_chat_image_count_and_total_share_restore_limits(self):
        self.assertIn("len(image_files) > 500",TEXT)
        self.assertIn("image_total > 128 * 1024 * 1024",TEXT)
        self.assertIn("8 * 1024 * 1024",TEXT)
    def test_image_names_keep_existing_compatibility_pattern(self):
        self.assertIn('r"[0-9a-f]{32}\\.jpg"',TEXT)
if __name__=="__main__": unittest.main()
