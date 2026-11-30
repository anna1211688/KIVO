"""Source guards for Config.ini previous-generation recovery behavior."""
import ast
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
APP=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="App")
SAVE=next(n for n in APP.body if isinstance(n,ast.FunctionDef) and n.name=="_save_config_inner")
TEXT=ast.get_source_segment(SOURCE,SAVE)
class ConfigBackupRotationGuards(unittest.TestCase):
    def test_previous_config_is_backed_up_before_primary_replace(self):
        rotation=TEXT.index("_old_text = raw.decode(enc)")
        backup=TEXT.index('_atomic_write(CONFIG_PATH + ".bak", _old_text)',rotation)
        primary=TEXT.index('_atomic_write(CONFIG_PATH, _text)',backup)
        self.assertLess(backup,primary)
    def test_existing_backup_is_not_overwritten_with_new_config(self):
        self.assertNotIn('_atomic_write(CONFIG_PATH + ".bak", _text)  # 同上',TEXT)
    def test_initial_config_still_gets_recovery_copy(self):
        self.assertIn('if not os.path.exists(CONFIG_PATH + ".bak")',TEXT)
        self.assertIn('_atomic_write(CONFIG_PATH + ".bak", _text)',TEXT)
if __name__=="__main__": unittest.main()
