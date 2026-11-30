"""Regression guards for bounded AI memory loading."""
import pathlib
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
START=SOURCE.index("    def _load_ai_memory(self):")
END=SOURCE.index("    def _store_ai_memory(self):",START)
BLOCK=SOURCE[START:END]
class AIMemoryReadLimitTests(unittest.TestCase):
    def test_primary_and_backup_reads_are_size_bounded(self):
        self.assertIn("max_file_bytes = 2 * 1024 * 1024",BLOCK)
        self.assertIn("os.path.getsize(p) <= max_file_bytes",BLOCK)
        self.assertIn("raw = f.read(max_file_bytes + 1)",BLOCK)
        self.assertIn("if len(raw) > max_file_bytes:",BLOCK)
    def test_existing_backup_fallback_and_item_cap_remain(self):
        self.assertIn("(AI_MEMORY_PATH, AI_MEMORY_PATH + \".bak\")",BLOCK)
        self.assertIn("return out[:100]",BLOCK)
        self.assertIn("tx.strip()[:500]",BLOCK)
if __name__=="__main__": unittest.main()
