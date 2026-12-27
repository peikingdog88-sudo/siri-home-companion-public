#!/usr/bin/env python3
"""Offline self-tests for the non-device parts of the morning butler.

Covers: sleep XML/TSV/no-data, ICS parsing, morning_brief --mock, and the
DeepSeek/OpenAI HTTP request path against a local mock server (no real key or
internet needed). Run: python3 scripts/selftest.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import morning_brief  # noqa: E402
import sleep_report  # noqa: E402

PASS = 0
FAIL = 0
FAKE_KEY = "test-key-not-a-real-secret"
AI_TEXT = "早上好，这是本地 mock API 返回的晨报。"


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS  {name}")
    else:
        FAIL += 1
        print(f"FAIL  {name} {detail}")


class Handler(BaseHTTPRequestHandler):
    requests: list[dict] = []

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode())
        Handler.requests.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
        payload = {
            "choices": [{"message": {"role": "assistant", "content": AI_TEXT}}],
        }
        data = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):  # silence
        save = getattr(Handler, "quiet", True)
        if not save:
            super().log_message(*args)


def test_sleep() -> None:
    xml = (ROOT / "tests" / "sample_sleep.xml") if (ROOT / "tests" / "sample_sleep.xml").exists() else None
    sample = """<?xml version="1.0"?><HealthData>
<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" startDate="2026-12-27 23:10:00 +0800" endDate="2026-12-28 01:00:00 +0800" value="HKCategoryValueSleepAnalysisAsleepCore"/>
<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" startDate="2026-12-28 01:00:00 +0800" endDate="2026-12-28 02:30:00 +0800" value="HKCategoryValueSleepAnalysisAsleepDeep"/>
<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" startDate="2026-12-28 02:30:00 +0800" endDate="2026-12-28 04:00:00 +0800" value="HKCategoryValueSleepAnalysisAsleepCore"/>
<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" startDate="2026-12-28 04:00:00 +0800" endDate="2026-12-28 05:00:00 +0800" value="HKCategoryValueSleepAnalysisAsleepREM"/>
<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" startDate="2026-12-28 05:00:00 +0800" endDate="2026-12-28 05:15:00 +0800" value="HKCategoryValueSleepAnalysisAwake"/>
<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" startDate="2026-12-28 05:15:00 +0800" endDate="2026-12-28 07:10:00 +0800" value="HKCategoryValueSleepAnalysisAsleepCore"/>
</HealthData>"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "s.xml"
        p.write_text(sample)
        res = sleep_report.analyze(sleep_report.read_health_export(p), date(2026, 12, 28))
        check("sleep xml: 7h45m", res["status"] == "ok" and abs(res["asleep_hours"] - 7.75) < 0.01, str(res))
        check("sleep xml: start/wake", res.get("sleep_start_hhmm") == "23:10" and res.get("wake_time_hhmm") == "07:10")
        check("sleep xml: quality", res.get("quality") == "良好")
        # TSV path
        tsv = Path(td) / "samples.txt"
        tsv.write_text(
            "2026-12-27 23:10:00 +0800|2026-12-28 01:00:00 +0800|Core|Apple Watch\n"
            "2026-12-28 01:00:00 +0800|2026-12-28 02:30:00 +0800|Deep|Apple Watch\n"
            "2026-12-28 02:30:00 +0800|2026-12-28 04:00:00 +0800|Core|Apple Watch\n"
            "2026-12-28 04:00:00 +0800|2026-12-28 05:00:00 +0800|REM|Apple Watch\n"
            "2026-12-28 05:00:00 +0800|2026-12-28 05:15:00 +0800|Awake|Apple Watch\n"
            "2026-12-28 05:15:00 +0800|2026-12-28 07:10:00 +0800|Core|Apple Watch\n"
        )
        res2 = sleep_report.analyze(sleep_report.read_tsv(tsv), date(2026, 12, 28))
        check("sleep tsv: 7h45m", res2["status"] == "ok" and abs(res2["asleep_hours"] - 7.75) < 0.01)
        # Only InBed -> no_data
        inbed = Path(td) / "inbed.txt"
        inbed.write_text("2026-12-27 23:00:00 +0800|2026-12-28 07:00:00 +0800|In Bed|Apple Watch\n")
        res3 = sleep_report.analyze(sleep_report.read_tsv(inbed), date(2026, 12, 28))
        check("sleep in-bed-only -> no_data", res3["status"] == "no_data")
        # empty
        res4 = sleep_report.analyze([], date(2026, 12, 28))
        check("sleep empty -> no_data", res4["status"] == "no_data")
    check("sleep sample file exists", xml is not None)


def test_ics() -> None:
    ics = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
SUMMARY:组会
DTSTART;TZID=Asia/Shanghai:20261228T100000
DTEND;TZID=Asia/Shanghai:20261228T113000
END:VEVENT
BEGIN:VEVENT
SUMMARY:看牙
DTSTART:20261228T150000
DTEND:20261228T160000
END:VEVENT
BEGIN:VEVENT
SUMMARY:明天的事
DTSTART:20261229T090000
DTEND:20261229T100000
END:VEVENT
END:VCALENDAR
"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "x.ics"
        p.write_text(ics)
        events = morning_brief.load_ics(str(p), date(2026, 12, 28))
        check("ics: 2 events today", len(events) == 2, str(events))
        check("ics: 10:00 组会", any(e["summary"] == "组会" and e["start"].endswith("10:00") for e in events))


def test_mock_brief() -> None:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "out"
        sleep = Path(td) / "sleep.json"
        sleep.write_text(json.dumps({"status": "ok", "message": "昨晚 23:10 入睡，07:10 起床，约 7.8 小时；质量参考：良好。"}))
        notif = Path(td) / "n.txt"
        notif.write_text("[微信] 导师 — 明天上午十点组会\n")
        ics = Path(td) / "x.ics"
        ics.write_text("BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:组会\nDTSTART:20261228T100000\nDTEND:20261228T113000\nEND:VEVENT\nEND:VCALENDAR\n")
        proc = subprocess.run(
            [sys.executable, "scripts/morning_brief.py", "--mock", "--date", "2026-12-28", "--sleep-json", str(sleep), "--notifications", str(notif), "--ics", str(ics), "--out-dir", str(out)],
            cwd=ROOT, capture_output=True, text=True,
        )
        check("mock brief: exit 0", proc.returncode == 0, proc.stderr[-300:])
        data = json.loads((out / "briefing.json").read_text())
        check("mock brief: fallback template", data["ai_status"] == "fallback_template")
        check("mock brief: sleep/calendar/notifications", "23:10" in data["text"] and "组会" in data["text"] and "导师" in data["text"])
        check("mock brief: payload calendar", len(data["payload"]["calendar"]) == 1)


def test_ai_http() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    old = morning_brief.DEEPSEEK_URL
    morning_brief.DEEPSEEK_URL = f"http://127.0.0.1:{port}/v1/chat/completions"
    try:
        text = morning_brief.call_ai(provider="deepseek", api_key=FAKE_KEY, model="test-model", user_payload={"hello": "world"})
        check("ai http: returns content", text == AI_TEXT)
        check("ai http: request shape", bool(Handler.requests))
        if Handler.requests:
            r = Handler.requests[-1]
            check("ai http: bearer header", r["auth"] == f"Bearer {FAKE_KEY}")
            check("ai http: model/messages", r["body"].get("model") == "test-model" and len(r["body"].get("messages", [])) == 2)
        # full main() with AI path and local endpoint
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "out"
            old_env = os.environ.get("DEEPSEEK_API_KEY")
            os.environ["DEEPSEEK_API_KEY"] = FAKE_KEY
            old_argv = sys.argv
            sys.argv = ["morning_brief.py", "--date", "2026-12-28", "--no-weather", "--provider", "deepseek", "--model", "test-model", "--out-dir", str(out)]
            try:
                rc = morning_brief.main()
            finally:
                sys.argv = old_argv
                if old_env is None:
                    os.environ.pop("DEEPSEEK_API_KEY", None)
                else:
                    os.environ["DEEPSEEK_API_KEY"] = old_env
            check("ai main: exit 0", rc == 0)
            data = json.loads((out / "briefing.json").read_text())
            check("ai main: uses API text", data["text"] == AI_TEXT and data["ai_status"].startswith("deepseek"))
    finally:
        morning_brief.DEEPSEEK_URL = old
        server.shutdown()
        server.server_close()


def main() -> int:
    test_sleep()
    test_ics()
    test_mock_brief()
    test_ai_http()
    print(f"\n{PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
