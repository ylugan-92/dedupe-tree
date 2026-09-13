# dedupe-tree

Duplicate files pile up in download folders and build caches. This tool
walks a tree, hashes candidates, and prints what you could reclaim.

## What it does

- groups files by size first, so only same-size files get hashed
- hashes with sha256, reading in 1 MiB chunks
- caches digests in sqlite keyed by path, size, and mtime
- keeps the shortest path in each group as the copy to keep
- reports reclaimable bytes as size * (members - 1)

## Usage

    python src/cli.py ~/Downloads --min-bytes 4096

JSON for scripts:

    python src/cli.py ~/Downloads --min-bytes 4096 --json

Exit codes: 0 when nothing is duplicated, 1 when groups were found,
2 on a bad argument or unreadable root.

## Caveats

- symlinks are not followed
- hard links count as separate files
- mtime changes force a rehash of that file
- the cache file is optional; pass --cache to enable it

## Tests

    python -m unittest discover -s tests
