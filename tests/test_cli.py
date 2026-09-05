import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cli import run


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_tree_exits_zero(self):
        self.assertEqual(run([str(self.root)]), 0)

    def test_json_reports_groups(self):
        (self.root / "one.bin").write_bytes(b"z" * 2048)
        (self.root / "two.bin").write_bytes(b"z" * 2048)
        code = run([str(self.root), "--json", "--min-bytes", "1024"])
        self.assertEqual(code, 1)

    def test_text_mode_runs(self):
        (self.root / "one.bin").write_bytes(b"q" * 512)
        (self.root / "two.bin").write_bytes(b"q" * 512)
        self.assertEqual(run([str(self.root), "--min-bytes", "256"]), 1)

    def test_missing_root_exits_two(self):
        self.assertEqual(run([str(self.root / "nope")]), 2)

    def test_negative_min_bytes_exits_two(self):
        self.assertEqual(run([str(self.root), "--min-bytes", "-1"]), 2)


if __name__ == "__main__":
    unittest.main()
