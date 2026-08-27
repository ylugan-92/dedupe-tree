import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dedupe import HashCache, build_groups, digest_file, iter_files
from model import ScanStats


class DedupeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.txt").write_bytes(b"x" * 4096)
        (self.root / "b.txt").write_bytes(b"x" * 4096)
        (self.root / "small.txt").write_bytes(b"x" * 10)
        (self.root / "c.txt").write_bytes(b"y" * 4096)

    def tearDown(self):
        self.tmp.cleanup()

    def test_digest_is_stable(self):
        first = digest_file(self.root / "a.txt")
        second = digest_file(self.root / "a.txt")
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_min_bytes_skips_small_files(self):
        entries = list(iter_files(self.root, 4096))
        self.assertEqual(len(entries), 3)

    def test_groups_pair_by_content(self):
        stats = ScanStats()
        with HashCache(None) as cache:
            groups = build_groups(iter_files(self.root, 4096), cache, stats)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].wasted_bytes, 4096)
        self.assertEqual(stats.files_seen, 3)

    def test_cache_reuses_digests(self):
        db = self.root / "cache.sqlite"
        first = ScanStats()
        with HashCache(db) as cache:
            build_groups(iter_files(self.root, 4096), cache, first)
        second = ScanStats()
        with HashCache(db) as cache:
            build_groups(iter_files(self.root, 4096), cache, second)
        self.assertEqual(second.cache_hits, 3)
        self.assertEqual(second.hashed, 0)


if __name__ == "__main__":
    unittest.main()
