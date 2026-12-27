#!/usr/bin/env python3
"""Analyze last night's sleep from an Apple Health export or a simple JSON.

No AI / no network. It answers: when did I fall asleep, when did I wake up,
how long did I sleep, and a rough quality label based on duration/efficiency
and sleep stages. It is a personal reference, not a medical report.

Inputs:
  * Apple Health export: export.xml (or the export.zip containing
    apple_health_export/export.xml). Get it from iPhone Health app -> profile
    picture -> Export All Health Data.
  * JSON: {"samples": [{"start": "...", "end": "...", "stage": "core"}]}
    stage/values: in_bed, asleep, core, deep, rem, awake, unspecified.
  * A shortcut can write such JSON to iCloud (see docs/HEALTH.md).

Examples:
  python3 scripts/sleep_report.py --health-export ~/Downloads/export.zip
  python3 scripts/sleep_report.py --json sleep.json --date 2026-12-28
  python3 scripts/sleep_report.py --health-export export.xml --json-out /tmp/sleep.json
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree as ET

SLEEP_TYPE = "HKCategoryTypeIdentifierSleepAnalysis"

# Apple Health export strings / numeric raw values -> normalized stage.
STAGE_MAP = {
    "HKCategoryValueSleepAnalysisInBed": "in_bed",
    "HKCategoryValueSleepAnalysisAsleep": "asleep",
    "HKCategoryValueSleepAnalysisAsleepUnspecified": "asleep",
    "HKCategoryValueSleepAnalysisAsleepCore": "core",
    "HKCategoryValueSleepAnalysisAsleepDeep": "deep",
    "HKCategoryValueSleepAnalysisAsleepREM": "rem",
    "HKCategoryValueSleepAnalysisAwake": "awake",
    "0": "in_bed",
    "1": "asleep",
    "2": "awake",
    "3": "core",
    "4": "deep",
    "5": "rem",
    "6": "asleep",
    "asleep": "asleep",
    "core": "core",
    "deep": "deep",
    "rem": "rem",
    "awake": "awake",
    "in_bed": "in_bed",
    "inbed": "in_bed",
    "in bed": "in_bed",
    "in_bed": "in_bed",
    "awake": "awake",
    "asleep core": "core",
    "asleep deep": "deep",
    "asleep rem": "rem",
    "核心": "core",
    "核心睡眠": "core",
    "深睡": "deep",
    "深度睡眠": "deep",
    "快速眼动": "rem",
    "快速眼动睡眠": "rem",
    "清醒": "awake",
    "卧床": "in_bed",
    "在床上": "in_bed",
    "睡眠": "asleep",
    "睡着": "asleep",
    "unspecified": "asleep",
    "asleepunspecified": "asleep",
}
ASLEEP_STAGES = {"asleep", "core", "deep", "rem"}

DEFAULT_ICLOUD_TSV = (
    Path.home()
    / "Library/Mobile Documents/com~apple~CloudDocs/Shortcuts/SiriLogs/sleep-samples.txt"
)


def parse_dt(value: str) -> datetime:
    value = value.strip()
    for fmt in (
        "%Y-%m-%d %H:%M:%S %z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
    ):
        try:
            dt = datetime.strptime(value, fmt)
            return dt if dt.tzinfo else dt.astimezone()
        except ValueError:
            continue
    raise ValueError(f"unrecognized datetime: {value!r}")


def normalize_stage(raw: str) -> str:
    key = str(raw).strip()
    if key in STAGE_MAP:
        return STAGE_MAP[key]
    lower = key.lower()
    if lower in STAGE_MAP:
        return STAGE_MAP[lower]
    if "inbed" in lower:
        return "in_bed"
    if "awake" in lower:
        return "awake"
    if "deep" in lower:
        return "deep"
    if "rem" in lower:
        return "rem"
    if "core" in lower:
        return "core"
    return "asleep"


def read_health_export(path: Path) -> list[dict]:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.endswith("export.xml")]
            if not names:
                raise SystemExit(f"{path}: 没有找到 apple_health_export/export.xml")
            with zf.open(names[0]) as fh:
                return parse_health_xml(fh)
    return parse_health_xml(path.open("rb"))


def parse_health_xml(stream) -> list[dict]:
    samples: list[dict] = []
    for _event, elem in ET.iterparse(stream, events=("end",)):
        if not elem.tag.endswith("Record"):
            continue
        if elem.attrib.get("type") != SLEEP_TYPE:
            elem.clear()
            continue
        try:
            start = parse_dt(elem.attrib["startDate"])
            end = parse_dt(elem.attrib["endDate"])
        except (KeyError, ValueError):
            elem.clear()
            continue
        if end <= start:
            elem.clear()
            continue
        samples.append(
            {
                "start": start,
                "end": end,
                "stage": normalize_stage(elem.attrib.get("value", "")),
                "source": elem.attrib.get("sourceName", "unknown"),
            }
        )
        elem.clear()
    return samples


def read_tsv(path: Path) -> list[dict]:
    """Read `start|end|stage|source` lines written by 睡眠导出.shortcut."""
    if not path.exists():
        return []
    samples = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        try:
            start = parse_dt(parts[0])
            end = parse_dt(parts[1])
        except ValueError:
            continue
        if end <= start:
            continue
        samples.append(
            {
                "start": start,
                "end": end,
                "stage": normalize_stage(parts[2]),
                "source": parts[3] if len(parts) > 3 and parts[3] else "shortcut",
            }
        )
    return samples


def read_json(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("samples", payload) if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise SystemExit(f"{path}: expected a list or {{'samples': [...]}}")
    samples = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        start = parse_dt(str(row.get("start") or row.get("startDate")))
        end = parse_dt(str(row.get("end") or row.get("endDate")))
        if end <= start:
            continue
        samples.append(
            {
                "start": start,
                "end": end,
                "stage": normalize_stage(row.get("stage") or row.get("value") or ""),
                "source": str(row.get("source") or row.get("sourceName") or "shortcut"),
            }
        )
    return samples


def merge(intervals: Iterable[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    ordered = sorted(intervals)
    merged: list[list[datetime]] = []
    for start, end in ordered:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)
    return [(a, b) for a, b in merged]


def minutes(intervals: Iterable[tuple[datetime, datetime]]) -> float:
    return sum((b - a).total_seconds() for a, b in intervals) / 60.0


def hhmm(dt: datetime) -> str:
    return dt.astimezone().strftime("%H:%M")


def window_for(target: date, start_hour: int, end_hour: int) -> tuple[datetime, datetime]:
    local_tz = datetime.now().astimezone().tzinfo
    start = datetime.combine(target - timedelta(days=1), time(hour=start_hour), tzinfo=local_tz)
    end = datetime.combine(target, time(hour=end_hour), tzinfo=local_tz)
    return start, end


def analyze(samples: list[dict], target: date, start_hour: int = 18, end_hour: int = 12) -> dict:
    win_start, win_end = window_for(target, start_hour, end_hour)
    in_window = [s for s in samples if s["end"] > win_start and s["start"] < win_end]
    if not in_window:
        return {
            "status": "no_data",
            "target_date": target.isoformat(),
            "window": [win_start.isoformat(), win_end.isoformat()],
            "message": "昨晚没有睡眠数据：可能没戴 Apple Watch、没开睡眠专注，或还没起床。",
        }

    # Phone and Watch can both write samples. Prefer a Watch source; otherwise
    # choose the source with the most asleep time so we don't double count.
    by_source: dict[str, list[dict]] = defaultdict(list)
    for sample in in_window:
        by_source[sample["source"]].append(sample)
    scored = []
    for source, rows in by_source.items():
        asleep = merge(
            (s["start"], s["end"]) for s in rows if s["stage"] in ASLEEP_STAGES
        )
        scored.append((minutes(asleep), source, rows))
    scored.sort(key=lambda item: (("watch" in item[1].lower()), item[0]), reverse=True)
    _, source, rows = scored[0]

    asleep = merge((s["start"], s["end"]) for s in rows if s["stage"] in ASLEEP_STAGES)
    awake = merge((s["start"], s["end"]) for s in rows if s["stage"] == "awake")
    in_bed = merge((s["start"], s["end"]) for s in rows if s["stage"] == "in_bed")
    if not asleep:
        return {
            "status": "no_data",
            "target_date": target.isoformat(),
            "window": [win_start.isoformat(), win_end.isoformat()],
            "source": source,
            "message": "昨晚没有深睡/睡眠阶段数据（只有上床记录或没戴表）；可以看睡眠 App 或等数据同步。",
        }

    stage_minutes: dict[str, float] = defaultdict(float)
    for s in rows:
        if s["stage"] in ASLEEP_STAGES:
            stage_minutes[s["stage"]] += (s["end"] - s["start"]).total_seconds() / 60.0
    asleep_min = minutes(asleep)
    awake_min = minutes(awake)
    in_bed_min = minutes(in_bed) if in_bed else asleep_min + awake_min
    efficiency = (asleep_min / in_bed_min * 100) if in_bed_min else None
    sleep_start, wake = asleep[0][0], asleep[-1][1]

    reasons: list[str] = []
    if 7.0 <= asleep_min / 60 <= 9.0:
        quality = "良好"
        reasons.append("时长在 7–9 小时")
    elif 6.0 <= asleep_min / 60 < 7.0 or 9.0 < asleep_min / 60 <= 10.0:
        quality = "一般"
        reasons.append("时长略短/略长")
    else:
        quality = "偏差"
        reasons.append("时长明显偏短或偏长")
    if efficiency is not None:
        if efficiency >= 90:
            reasons.append(f"睡眠效率约 {efficiency:.0f}%")
        elif efficiency >= 80:
            reasons.append(f"睡眠效率约 {efficiency:.0f}%（一般）")
            if quality == "良好":
                quality = "一般"
        else:
            reasons.append(f"睡眠效率约 {efficiency:.0f}%（偏低）")
            quality = "偏差"
    if awake_min >= 30:
        reasons.append(f"夜间清醒约 {awake_min:.0f} 分钟")
        if quality == "良好":
            quality = "一般"
    if stage_minutes.get("deep", 0) >= 60:
        reasons.append(f"深睡约 {stage_minutes['deep']:.0f} 分钟")
    if stage_minutes.get("rem", 0) >= 60:
        reasons.append(f"REM 约 {stage_minutes['rem']:.0f} 分钟")

    return {
        "status": "ok",
        "target_date": target.isoformat(),
        "window": [win_start.isoformat(), win_end.isoformat()],
        "source": source,
        "sleep_start": sleep_start.isoformat(),
        "wake_time": wake.isoformat(),
        "sleep_start_hhmm": hhmm(sleep_start),
        "wake_time_hhmm": hhmm(wake),
        "asleep_minutes": round(asleep_min, 1),
        "asleep_hours": round(asleep_min / 60, 2),
        "in_bed_minutes": round(in_bed_min, 1),
        "efficiency_percent": round(efficiency, 1) if efficiency is not None else None,
        "awake_minutes": round(awake_min, 1),
        "stages_minutes": {k: round(v, 1) for k, v in stage_minutes.items()},
        "quality": quality,
        "quality_reasons": reasons,
        "message": (
            f"昨晚 {hhmm(sleep_start)} 入睡，{hhmm(wake)} 起床，"
            f"约 {asleep_min / 60:.1f} 小时；质量参考：{quality}。"
        ),
        "disclaimer": "仅基于 Health 睡眠样本的粗略参考，不是医疗建议。",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--health-export", type=Path, help="export.xml 或 export.zip")
    source.add_argument("--json", type=Path, help="JSON samples")
    source.add_argument(
        "--tsv",
        nargs="?",
        const=DEFAULT_ICLOUD_TSV,
        type=Path,
        help=f"TSV samples from 睡眠导出.shortcut（默认 {DEFAULT_ICLOUD_TSV}）",
    )
    parser.add_argument("--date", type=str, default=None, help="起床日期 YYYY-MM-DD（默认今天）")
    parser.add_argument("--window-start-hour", type=int, default=18, help="前一日几点开始算（默认 18）")
    parser.add_argument("--window-end-hour", type=int, default=12, help="当天几点结束算（默认 12）")
    parser.add_argument("--json-out", type=Path, default=None, help="把结果写入 JSON")
    args = parser.parse_args()

    target = date.fromisoformat(args.date) if args.date else date.today()
    if args.health_export:
        samples = read_health_export(args.health_export)
    elif args.json:
        samples = read_json(args.json)
    else:
        samples = read_tsv(args.tsv)
    result = analyze(samples, target, args.window_start_hour, args.window_end_hour)
    if args.json_out:
        args.json_out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
