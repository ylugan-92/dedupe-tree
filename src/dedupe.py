"""Walk a tree, hash candidates, and group duplicates."""

from __future__ import annotations

import hashlib
import os
import sqlite3
from pathlib import Path
from typing import Iterator

from model import DuplicateGroup, FileEntry, ScanStats

CHUNK = 1 << 20


def iter_files(root: Path, min_bytes: int) -> Iterator[FileEntry]:
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for name in sorted(filenames):
            path = Path(dirpath) / name
            try:
                stat = path.stat()
            except OSError:
                continue
            if not path.is_file() or stat.st_size < min_bytes:
                continue
            yield FileEntry(path=path, size=stat.st_size)


def digest_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


class HashCache:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path
        self._conn = None

    def __enter__(self) -> "HashCache":
        if self.db_path is not None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(self.db_path)
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS hashes ("
                "path TEXT PRIMARY KEY, size INTEGER, mtime REAL, digest TEXT)"
            )
        return self

    def __exit__(self, *exc) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def lookup(self, entry: FileEntry) -> str | None:
        if self._conn is None:
            return None
        mtime = entry.path.stat().st_mtime
        row = self._conn.execute(
            "SELECT size, mtime, digest FROM hashes WHERE path = ?",
            (str(entry.path),),
        ).fetchone()
        if row is None:
            return None
        size, stored_mtime, digest = row
        if size == entry.size and abs(stored_mtime - mtime) < 1e-6:
            return digest
        return None

    def store(self, entry: FileEntry, digest: str) -> None:
        if self._conn is None:
            return
        mtime = entry.path.stat().st_mtime
        self._conn.execute(
            "INSERT OR REPLACE INTO hashes (path, size, mtime, digest) VALUES (?, ?, ?, ?)",
            (str(entry.path), entry.size, mtime, digest),
        )
        self._conn.commit()


def build_groups(entries, cache, stats) -> list[DuplicateGroup]:
    by_size: dict[int, list[FileEntry]] = {}
    for entry in entries:
        by_size.setdefault(entry.size, []).append(entry)
    groups: list[DuplicateGroup] = []
    for size in sorted(by_size, reverse=True):
        bucket = by_size[size]
        if len(bucket) < 2:
            stats.skipped += len(bucket)
            continue
        by_digest: dict[str, list[Path]] = {}
        for entry in bucket:
            digest = cache.lookup(entry)
            cached = digest is not None
            if digest is None:
                digest = digest_file(entry.path)
                cache.store(entry, digest)
            stats.record(entry, cached)
            by_digest.setdefault(digest, []).append(entry.path)
        for digest, paths in by_digest.items():
            if len(paths) > 1:
                groups.append(DuplicateGroup(size=size, digest=digest, members=paths))
    groups.sort(key=lambda group: group.wasted_bytes, reverse=True)
    return groups


def summarize(groups: list[DuplicateGroup]) -> int:
    return sum(group.wasted_bytes for group in groups)
