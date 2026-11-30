"""KIVO 2.0 regression guards for atomic XHS gallery downloads."""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)
APP = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == "App")


def _method(name):
    for n in ast.walk(APP):
        if isinstance(n, ast.FunctionDef) and n.name == name:
            return n
    raise AssertionError(name)


class AtomicDownloadRegressionTests(unittest.TestCase):
    def setUp(self):
        self.panel = ast.get_source_segment(SOURCE, _method("_build_dl_panel"))
        start = self.panel.index("        def dl_fetch_file(")
        end = self.panel.index("        def resolve_outdir(", start)
        self.fetch = self.panel[start:end]

    def test_temp_file_in_destination_directory(self):
        self.assertIn('suffix=".part"', self.fetch)
        self.assertIn('dir=os.path.dirname(os.path.abspath(path))', self.fetch)

    def test_size_cap_and_declared_length_validation(self):
        self.assertIn('4 * 1024 * 1024 * 1024', self.fetch)
        self.assertIn('got != total_bytes', self.fetch)

    def test_flush_and_atomic_replace(self):
        self.assertIn('fp.flush()', self.fetch)
        self.assertIn('os.fsync(fp.fileno())', self.fetch)
        self.assertIn('os.replace(temp_path, path)', self.fetch)

    def test_failure_cleanup(self):
        self.assertIn('finally:', self.fetch)
        self.assertIn('os.remove(temp_path)', self.fetch)

    def test_gallery_paths_still_use_shared_fetch(self):
        self.assertIn('dl_fetch_file(mu, path, i, total)', self.panel)
        self.assertIn('dl_fetch_file(it["url"], os.path.join(outdir, it["fname"]), n, len(todo))', self.panel)


if __name__ == "__main__":
    unittest.main()
