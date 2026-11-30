"""Behavioral tests for the one-generation JSON backup writer."""
import ast
import os
import pathlib
import tempfile
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
NODE=next(n for n in TREE.body if isinstance(n,ast.FunctionDef) and n.name=="_write_with_bak")

def make_writer(atomic_write):
    ns={"os":os,"_atomic_write":atomic_write}
    exec(compile(ast.Module(body=[NODE],type_ignores=[]),"main.py","exec"),ns)
    return ns["_write_with_bak"]

class WriteWithBackupTests(unittest.TestCase):
    def test_previous_generation_is_kept_in_backup(self):
        with tempfile.TemporaryDirectory() as td:
            path=os.path.join(td,"data.json")
            pathlib.Path(path).write_text('{"version":1}',encoding="utf-8")
            make_writer(lambda p,t:pathlib.Path(p).write_text(t,encoding="utf-8"))(path,'{"version":2}')
            self.assertEqual(pathlib.Path(path).read_text(encoding="utf-8"),'{"version":2}')
            self.assertEqual(pathlib.Path(path+".bak").read_text(encoding="utf-8"),'{"version":1}')
    def test_backup_failure_does_not_block_primary_save(self):
        with tempfile.TemporaryDirectory() as td:
            path=os.path.join(td,"data.json")
            pathlib.Path(path).write_text("old",encoding="utf-8")
            def atomic(p,t):
                if p.endswith(".bak"): raise OSError("simulated backup failure")
                pathlib.Path(p).write_text(t,encoding="utf-8")
            make_writer(atomic)(path,"new")
            self.assertEqual(pathlib.Path(path).read_text(encoding="utf-8"),"new")
            self.assertFalse(os.path.exists(path+".bak"))
if __name__=="__main__": unittest.main()
