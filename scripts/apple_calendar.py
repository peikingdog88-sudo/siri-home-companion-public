#!/usr/bin/env python3
"""Read today's events from the Mac's local Apple Calendar (Calendar.app).

This is the "Apple 本地日历" source: it uses Calendar.app's AppleScript API,
which needs a one-time Automation permission (System Settings -> Privacy &
Security -> Automation -> DeepSeek Harness -> Calendar). It reads the
calendars already visible in Calendar.app; Outlook events show up here only if
Outlook is syncing them into Calendar (or you imported an ICS).

Usage:
    python3 scripts/apple_calendar.py --date 2026-12-28
    python3 scripts/apple_calendar.py --date 2026-12-28 --out /tmp/cal.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "apple_calendar.applescript"


def _unix_from_apple_epoch(value: float) -> float:
    # AppleScript's epoch is local 1970-01-01 00:00; Unix epoch is UTC.
    offset = datetime.now().astimezone().utcoffset().total_seconds()
    return value - offset


def events_for_date(target: date, timeout: int = 20) -> list[dict]:
    proc = subprocess.run(
        ["/usr/bin/osascript", str(SCRIPT), str(target.year), str(target.month), str(target.day)],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"osascript exit {proc.returncode}")
    events: list[dict] = []
    tz = datetime.now().astimezone().tzinfo
    for raw in proc.stdout.splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split("|")
        if len(parts) < 5:
            continue
        try:
            start = datetime.fromtimestamp(_unix_from_apple_epoch(float(parts[2])), tz)
            end = datetime.fromtimestamp(_unix_from_apple_epoch(float(parts[3])), tz)
        except (ValueError, OverflowError, OSError):
            continue
        events.append(
            {
                "summary": parts[1] or "（无标题）",
                "start": start.isoformat(timespec="minutes"),
                "end": end.isoformat(timespec="minutes"),
                "all_day": parts[4].strip() == "1",
                "calendar": parts[0],
                "location": ("" if len(parts) <= 5 or parts[5] in ("missing value", "") else parts[5]),
            }
        )
    return sorted(events, key=lambda e: e["start"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=None, help="YYYY-MM-DD; default today")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    target = date.fromisoformat(args.date) if args.date else date.today()
    try:
        events = events_for_date(target)
    except Exception as exc:  # noqa: BLE001
        print(f"读取 Apple 日历失败: {exc}", file=sys.stderr)
        print("请确认：日历 App 里已经有账户/日历；系统设置 → 隐私与安全性 → 自动化 → DeepSeek Harness → 日历 已允许。", file=sys.stderr)
        return 1
    payload = {"source": "apple_calendar", "date": target.isoformat(), "events": events}
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
