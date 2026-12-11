import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dedupe import iter_files


class MinBytesTest(unittest.TestCase):
    def test_boundary_is_inclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "edge.bin").write_bytes(b"a" * 4096)
            (root / "under.bin").write_bytes(b"a" * 4095)
            names = [entry.name for entry in iter_files(root, 4096)]
        self.assertEqual(names, ["edge.bin"])


if __name__ == "__main__":
    unittest.main()
