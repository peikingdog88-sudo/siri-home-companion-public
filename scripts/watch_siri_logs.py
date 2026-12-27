#!/usr/bin/env python3
"""Read / follow the iCloud log bridge used by the iPhone shortcuts.

iPhone shortcuts append to iCloud Drive/Shortcuts/SiriLogs/*.txt; the Mac's
iCloud Drive sync client makes those files readable here (usually within
seconds, occasionally a minute or more). This is near-real-time, not a live
socket: the iPhone writes, iCloud syncs, then this script sees it.

Usage:
    python3 scripts/watch_siri_logs.py --once
    python3 scripts/watch_siri_logs.py --follow
    python3 scripts/watch_siri_logs.py --once --lines 50
    python3 scripts/watch_siri_logs.py --dir /path/to/SiriLogs --once
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

DEFAULT_DIR = (
    Path.home()
    / "Library/Mobile Documents/com~apple~CloudDocs/Shortcuts/SiriLogs"
)


def tail_lines(path: Path, count: int) -> list[str]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[-count:]


def print_once(log_dir: Path, count: int) -> None:
    if not log_dir.exists():
        print(f"日志目录不存在: {log_dir}")
        print("请先在 iPhone 上导入并从「通知收集/测试记录」等快捷指令写入一次。")
        return
    files = sorted(p for p in log_dir.glob("*.txt") if p.name != "README.txt")
    if not files:
        print(f"目录存在但还没有日志: {log_dir}")
        return
    for path in files:
        lines = tail_lines(path, count)
        print(f"\n===== {path.name}（最近 {len(lines)} 行）=====")
        print("\n".join(lines) if lines else "（空）")


def follow(log_dir: Path) -> None:
    print(f"跟随 iCloud 日志目录: {log_dir}")
    print("（iPhone 写入 → iCloud 同步 → 这里出现；Ctrl-C 结束）")
    offsets: dict[Path, int] = {}
    while True:
        if log_dir.exists():
            for path in sorted(p for p in log_dir.glob("*.txt") if p.name != "README.txt"):
                try:
                    size = path.stat().st_size
                    old = offsets.get(path, 0)
                    if size < old:
                        old = 0
                    if size > old:
                        with path.open("rb") as fh:
                            fh.seek(old)
                            data = fh.read(size - old)
                        offsets[path] = size
                        text = data.decode("utf-8", errors="replace")
                        for line in text.splitlines():
                            print(f"[{path.name}] {line}", flush=True)
                    else:
                        offsets.setdefault(path, old)
                except OSError as exc:
                    print(f"[warn] {path.name}: {exc}", flush=True)
        time.sleep(2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--lines", type=int, default=30)
    parser.add_argument("--once", action="store_true", help="只打印最近日志")
    parser.add_argument("--follow", action="store_true", help="持续跟随新日志")
    args = parser.parse_args()
    if args.follow:
        follow(args.dir)
    else:
        print_once(args.dir, args.lines)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
