"""Dataclasses shared by the dedupe scanner."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class FileEntry:
    path: Path
    size: int
    digest: str = ""

    @property
    def name(self) -> str:
        return self.path.name


@dataclass
class DuplicateGroup:
    size: int
    digest: str
    members: list[Path] = field(default_factory=list)

    @property
    def wasted_bytes(self) -> int:
        return self.size * max(0, len(self.members) - 1)

    def sorted_members(self) -> list[Path]:
        return sorted(self.members, key=lambda p: (len(str(p)), str(p)))

    def keep(self) -> Path:
        return self.sorted_members()[0]


@dataclass
class ScanStats:
    files_seen: int = 0
    bytes_seen: int = 0
    hashed: int = 0
    cache_hits: int = 0
    skipped: int = 0

    def record(self, entry: FileEntry, cached: bool) -> None:
        self.files_seen += 1
        self.bytes_seen += entry.size
        if cached:
            self.cache_hits += 1
        else:
            self.hashed += 1

    def as_dict(self) -> dict[str, int]:
        return {
            "files_seen": self.files_seen,
            "bytes_seen": self.bytes_seen,
            "hashed": self.hashed,
            "cache_hits": self.cache_hits,
            "skipped": self.skipped,
        }
