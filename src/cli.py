"""Command line entry point for the duplicate file finder."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dedupe import HashCache, build_groups, iter_files, summarize
from model import ScanStats


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dedupe",
        description="Group duplicate files by size and content hash.",
    )
    parser.add_argument("root", type=Path, help="directory to scan")
    parser.add_argument(
        "--min-bytes",
        type=int,
        default=1,
        help="skip files smaller than this many bytes",
    )
    parser.add_argument("--json", action="store_true", help="emit machine readable output")
    parser.add_argument("--cache", type=Path, default=None, help="sqlite hash cache path")
    return parser


def render_text(groups, stats: ScanStats) -> str:
    lines: list[str] = []
    for group in groups:
        lines.append(
            f"{group.wasted_bytes:>10} bytes  {group.digest[:12]}  {group.size} each"
        )
        keep = group.keep()
        for member in group.sorted_members():
            marker = "keep" if member == keep else "dup "
            lines.append(f"  {marker} {member}")
    lines.append("")
    lines.append(
        f"{stats.files_seen} files, {stats.hashed} hashed, "
        f"{stats.cache_hits} cached, {summarize(groups)} bytes reclaimable"
    )
    return "\n".join(lines)


def render_json(groups, stats: ScanStats) -> str:
    payload = {
        "stats": stats.as_dict(),
        "reclaimable_bytes": summarize(groups),
        "groups": [
            {
                "size": group.size,
                "digest": group.digest,
                "keep": str(group.keep()),
                "duplicates": [str(p) for p in group.sorted_members()[1:]],
                "wasted_bytes": group.wasted_bytes,
            }
            for group in groups
        ],
    }
    return json.dumps(payload, indent=2)


def run(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.min_bytes < 0:
        print("min-bytes must be zero or greater", file=sys.stderr)
        return 2
    if not args.root.is_dir():
        print(f"not a directory: {args.root}", file=sys.stderr)
        return 2
    stats = ScanStats()
    with HashCache(args.cache) as cache:
        groups = build_groups(iter_files(args.root, args.min_bytes), cache, stats)
    output = render_json(groups, stats) if args.json else render_text(groups, stats)
    print(output)
    return 1 if groups else 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
