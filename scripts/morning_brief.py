#!/usr/bin/env python3
"""Build the text for a personalized Siri morning briefing.

Collects: last-night sleep (sleep_report.py result), notifications captured by
the iOS 27 shortcut, Outlook calendar (ICS), weather (Open-Meteo), optional RSS
headlines. Sends the bundle to DeepSeek/OpenAI for a short spoken summary; if
no API key is available, falls back to a deterministic template.

Outputs:
    <out>/briefing.txt   spoken script (plain text)
    <out>/briefing.json  structured data + segments for the audio builder

Examples:
    python3 scripts/morning_brief.py --mock --out-dir /tmp/brief
    python3 scripts/morning_brief.py --sleep-json /tmp/sleep.json \
        --notifications "$HOME/Library/Mobile Documents/com~apple~CloudDocs/Shortcuts/SiriLogs/notifications.txt" \
        --ics ~/Downloads/outlook.ics --out-dir /tmp/brief
    DEEPSEEK_API_KEY=sk-... python3 scripts/morning_brief.py --provider deepseek ...
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree as ET

DEFAULT_LAT = 39.9042  # Beijing; override with --lat/--lon
DEFAULT_LON = 116.4074
DEFAULT_CITY = "北京"
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
USER_AGENT = "siri-morning-brief/0.1"
ICLOUD_LOGS = (
    Path.home()
    / "Library/Mobile Documents/com~apple~CloudDocs/Shortcuts/SiriLogs"
)
DEFAULT_NOTIFICATIONS = ICLOUD_LOGS / "notifications.txt"
DEFAULT_ICS = ICLOUD_LOGS / "outlook.ics"
DEFAULT_SLEEP_TSV = ICLOUD_LOGS / "sleep-samples.txt"
DEFAULT_SLEEP_JSON = ICLOUD_LOGS / "sleep.json"


def load_env_file() -> None:
    """Load <repo>/.env if present; never overrides already-set env vars."""
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for raw in env.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key and key not in os.environ:
            os.environ[key] = value


def http_get(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def load_sleep_from_tsv(path: Path | None, target: date) -> dict | None:
    """Run sleep_report.py's analysis over the iCloud TSV; None if unavailable."""
    if not path or not path.exists():
        return None
    import sleep_report  # same scripts/ directory

    try:
        samples = sleep_report.read_tsv(path)
        return sleep_report.analyze(samples, target)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] sleep tsv: {exc}", file=sys.stderr)
        return None


def load_apple_calendar(target: date) -> list[dict]:
    """Fallback: read local Apple Calendar (Calendar.app) via osascript."""
    try:
        import apple_calendar  # same scripts/ directory

        return apple_calendar.events_for_date(target)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] apple calendar: {exc}", file=sys.stderr)
        return []


def load_sleep(path: Path | None) -> dict | None:
    if not path or not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(data, dict) and data.get("status") == "no_data":
        return {"status": "no_data", "message": data.get("message", "昨晚没有睡眠数据。")}
    return data if isinstance(data, dict) else None


def load_notifications(path: Path | None, limit: int = 20) -> list[str]:
    if not path or not path.exists():
        return []
    lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    return lines[-limit:]


def unfold_ics(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines


def parse_ics_dt(value: str) -> datetime | None:
    value = value.strip()
    for fmt in ("%Y%m%dT%H%M%S", "%Y%m%dT%H%M", "%Y%m%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def load_ics(source: str | None, target: date) -> list[dict]:
    if not source:
        return []
    try:
        if source.startswith(("http://", "https://")):
            text = http_get(source, timeout=20).decode("utf-8", errors="replace")
        else:
            text = Path(source).expanduser().read_text(encoding="utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] calendar: {exc}", file=sys.stderr)
        return []
    lines = unfold_ics(text)
    events: list[dict] = []
    current: dict | None = None
    for line in lines:
        if line.startswith("BEGIN:VEVENT"):
            current = {}
            continue
        if line.startswith("END:VEVENT"):
            if current:
                events.append(current)
            current = None
            continue
        if current is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        name = key.split(";", 1)[0].upper()
        if name == "SUMMARY":
            current["summary"] = value.replace("\\,", ",").replace("\\n", " ").strip()
        elif name == "DTSTART":
            current["start"] = parse_ics_dt(value)
        elif name == "DTEND":
            current["end"] = parse_ics_dt(value)
        elif name == "LOCATION":
            current["location"] = value.strip()
    day_start = datetime.combine(target, datetime.min.time())
    day_end = day_start + timedelta(days=1)
    out = []
    for event in events:
        start = event.get("start")
        if not start:
            continue
        end = event.get("end") or start + timedelta(hours=1)
        if end <= day_start or start >= day_end:
            continue
        out.append(
            {
                "summary": event.get("summary", "（无标题）"),
                "start": start.isoformat(timespec="minutes"),
                "end": end.isoformat(timespec="minutes"),
                "all_day": start.hour == 0 and start.minute == 0 and end >= start + timedelta(hours=23),
            }
        )
    return sorted(out, key=lambda e: e["start"])


def fetch_weather(lat: float, lon: float, city: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "current": "temperature_2m,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "Asia/Shanghai",
            "forecast_days": "1",
        }
    )
    try:
        data = json.loads(http_get("https://api.open-meteo.com/v1/forecast?" + params).decode())
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] weather: {exc}", file=sys.stderr)
        return None
    current = data.get("current", {})
    daily = data.get("daily", {})
    return {
        "city": city,
        "temp_c": current.get("temperature_2m"),
        "weather_code": current.get("weather_code"),
        "high_c": (daily.get("temperature_2m_max") or [None])[0],
        "low_c": (daily.get("temperature_2m_min") or [None])[0],
        "rain_probability": (daily.get("precipitation_probability_max") or [None])[0],
    }


def weather_text(weather: dict | None) -> str:
    if not weather:
        return "天气数据暂时拿不到。"
    parts = [f"{weather['city']}现在 {weather['temp_c']}°C"]
    if weather.get("high_c") is not None:
        parts.append(f"今天 {weather['low_c']}–{weather['high_c']}°C")
    if weather.get("rain_probability") is not None:
        parts.append(f"降水概率 {weather['rain_probability']}%")
    if weather.get("simulated"):
        parts.append("模拟数据")
    return "，".join(parts) + "。"


def load_rss(urls: list[str], limit: int = 5) -> list[str]:
    titles: list[str] = []
    for url in urls:
        try:
            root = ET.fromstring(http_get(url, timeout=12))
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] rss {url}: {exc}", file=sys.stderr)
            continue
        for item in root.iter():
            tag = item.tag.split("}")[-1]
            if tag == "item":
                title = next(
                    (c.text.strip() for c in item if c.tag.split("}")[-1] == "title" and c.text), ""
                )
                if title:
                    titles.append(title)
                if len(titles) >= limit:
                    return titles
    return titles[:limit]


def sleep_text(sleep: dict | None) -> str:
    if not sleep:
        return "没有拿到昨晚的睡眠数据。"
    if sleep.get("status") == "no_data":
        return sleep.get("message", "昨晚没有睡眠数据。")
    return sleep.get("message", "睡眠数据格式不完整。")


def calendar_text(events: list[dict], target: date) -> str:
    if not events:
        return f"{target.month} 月 {target.day} 日没有日程。"
    chunks = []
    for event in events[:6]:
        start = event["start"][11:16]
        end = event["end"][11:16]
        when = "全天" if event.get("all_day") else f"{start}–{end}"
        chunks.append(f"{when} {event['summary']}")
    return "；".join(chunks) + "。"


def notifications_text(lines: list[str]) -> str:
    if not lines:
        return "没有新的通知摘要。"
    clean = [re.sub(r"\s+", " ", line) for line in lines[-8:]]
    return "；".join(clean) + "。"


def template_briefing(
    *,
    now: datetime,
    target: date,
    sleep: dict | None,
    events: list[dict],
    notifications: list[str],
    weather: dict | None,
    news: list[str],
) -> dict:
    hour = now.hour
    greeting = "早上好" if hour < 11 else ("下午好" if hour < 18 else "晚上好")
    parts = [
        f"{greeting}，今天是 {target.month} 月 {target.day} 日，星期{'一二三四五六日'[target.weekday()]}。",
        sleep_text(sleep),
        calendar_text(events, target),
        weather_text(weather),
        notifications_text(notifications),
    ]
    if news:
        parts.append("新闻方面：" + "；".join(news[:3]) + "。")
    parts.append("先喝口水，慢慢开始今天。")
    text = "".join(parts)
    return {
        "sections": {
            "greeting": greeting,
            "sleep": sleep_text(sleep),
            "calendar": calendar_text(events, target),
            "weather": weather_text(weather),
            "notifications": notifications_text(notifications),
            "news": "；".join(news[:5]) if news else "",
        },
        "text": text,
        "ai_status": "fallback_template",
    }


def call_ai(
    *,
    provider: str,
    api_key: str,
    model: str,
    user_payload: dict,
    timeout: int = 60,
) -> str:
    url = DEEPSEEK_URL if provider == "deepseek" else OPENAI_URL
    system = (
        "你是用户的晨间简报编辑，负责把昨晚睡眠、今天的日程、通知、天气和新闻"
        "写成一段可以直接朗读的中文晨报。要求：自然口语化，像朋友在耳边说话；"
        "总字数约 280–420 字，约 90–150 秒；不要用 Markdown、列表符号、表情或括号动作；"
        "不要编造数据里没有的信息；没有睡眠数据时就直说没有数据；"
        "先问候，再说睡眠，再说日程，再说通知，再说天气，最后一句轻收尾。"
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
    ]
    body = json.dumps({"model": model, "messages": messages}, ensure_ascii=False).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"].strip()


def main() -> int:
    load_env_file()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sleep-json", type=Path, default=None)
    parser.add_argument("--sleep-tsv", type=Path, default=None, help="睡眠导出 TSV；默认自动用 iCloud/SiriLogs/sleep-samples.txt")
    parser.add_argument("--notifications", type=Path, default=None, help="默认自动用 iCloud/SiriLogs/notifications.txt")
    parser.add_argument("--ics", default=os.environ.get("OUTLOOK_ICS_URL"), help="Outlook/Apple ICS file path or URL；默认读 OUTLOOK_ICS_URL 或 iCloud/SiriLogs/outlook.ics")
    parser.add_argument("--no-apple-calendar", action="store_true", help="不要回退读取 Mac 本地 Apple 日历")
    parser.add_argument("--rss", action="append", default=[], help="RSS/Atom URL; repeatable")
    parser.add_argument("--lat", type=float, default=float(os.environ.get("MORNING_LAT", DEFAULT_LAT)))
    parser.add_argument("--lon", type=float, default=float(os.environ.get("MORNING_LON", DEFAULT_LON)))
    parser.add_argument("--city", default=os.environ.get("MORNING_CITY", DEFAULT_CITY))
    parser.add_argument("--no-weather", action="store_true")
    parser.add_argument("--simulate-weather", action="store_true", help="使用演示天气（不联网；用于测试/离线）")
    parser.add_argument("--weather-json", type=Path, default=None, help="自定义天气 JSON")
    parser.add_argument("--date", default=None, help="target date YYYY-MM-DD; default today")
    parser.add_argument("--provider", choices=["deepseek", "openai", "mock"], default="deepseek")
    parser.add_argument("--model", default=None)
    parser.add_argument("--api-key", default=None, help="prefer env DEEPSEEK_API_KEY/OPENAI_API_KEY")
    parser.add_argument("--mock", action="store_true", help="force template, no network/API")
    parser.add_argument("--out-dir", type=Path, default=Path("briefing-out"))
    args = parser.parse_args()
    if not args.rss and os.environ.get("MORNING_RSS"):
        args.rss = [u.strip() for u in os.environ["MORNING_RSS"].split(",") if u.strip()]

    now = datetime.now().astimezone()
    target = date.fromisoformat(args.date) if args.date else now.date()
    if args.sleep_json:
        sleep = load_sleep(args.sleep_json)
    else:
        tsv_path = args.sleep_tsv
        if tsv_path is None and DEFAULT_SLEEP_TSV.exists():
            tsv_path = DEFAULT_SLEEP_TSV
        sleep = load_sleep_from_tsv(tsv_path, target)
        if sleep is None and DEFAULT_SLEEP_JSON.exists():
            sleep = load_sleep(DEFAULT_SLEEP_JSON)
    notifications_path = args.notifications
    if notifications_path is None and DEFAULT_NOTIFICATIONS.exists():
        notifications_path = DEFAULT_NOTIFICATIONS
    notifications = load_notifications(notifications_path)
    ics_source = args.ics
    if ics_source is None and DEFAULT_ICS.exists():
        ics_source = str(DEFAULT_ICS)
    events = load_ics(ics_source, target)
    calendar_source = "ics" if events else ""
    if not events and not args.no_apple_calendar:
        apple_events = load_apple_calendar(target)
        if apple_events:
            events = apple_events
            calendar_source = "apple_calendar"
    if args.weather_json and args.weather_json.exists():
        try:
            weather = json.loads(args.weather_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            weather = None
    elif args.simulate_weather:
        weather = {
            "city": args.city,
            "temp_c": 2,
            "weather_code": 1,
            "high_c": 4,
            "low_c": -1,
            "rain_probability": 10,
            "simulated": True,
        }
    elif args.no_weather or args.mock:
        weather = None
    else:
        weather = fetch_weather(args.lat, args.lon, args.city)
    news = [] if args.mock else load_rss(args.rss)

    payload = {
        "now": now.isoformat(timespec="minutes"),
        "target_date": target.isoformat(),
        "sleep": sleep,
        "calendar": events,
        "notifications": notifications,
        "weather": weather,
        "news": news,
    }

    provider = "mock" if args.mock else args.provider
    api_key = args.api_key or (
        os.environ.get("DEEPSEEK_API_KEY") if provider == "deepseek" else os.environ.get("OPENAI_API_KEY")
    )
    if provider != "mock" and not api_key:
        print(f"[warn] 未设置 {provider.upper()}_API_KEY；改用模板", file=sys.stderr)
        provider = "mock"
    if provider == "mock":
        result = template_briefing(
            now=now,
            target=target,
            sleep=sleep,
            events=events,
            notifications=notifications,
            weather=weather,
            news=news,
        )
    else:
        model = args.model or ("deepseek-chat" if provider == "deepseek" else "gpt-5.2")
        try:
            text = call_ai(
                provider=provider,
                api_key=api_key,
                model=model,
                user_payload=payload,
            )
            result = {
                "sections": {},
                "text": text,
                "ai_status": f"{provider}:{model}",
            }
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] AI failed: {exc}; 改用模板", file=sys.stderr)
            result = template_briefing(
                now=now,
                target=target,
                sleep=sleep,
                events=events,
                notifications=notifications,
                weather=weather,
                news=news,
            )
            result["ai_status"] = f"fallback_after_error: {exc}"

    payload["calendar_source"] = calendar_source
    result.update({"payload": payload, "generated_at": now.isoformat()})
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "briefing.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (args.out_dir / "briefing.txt").write_text(result["text"] + "\n", encoding="utf-8")
    print(result["text"])
    print(f"\n[written] {args.out_dir / 'briefing.txt'} (ai_status={result['ai_status']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
