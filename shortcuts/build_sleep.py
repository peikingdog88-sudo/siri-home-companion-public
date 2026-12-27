#!/usr/bin/env python3
"""Build the iPhone-only sleep-sample exporter (`睡眠导出.shortcut`).

It uses Find Health Samples (Type = Sleep, Start Date in the last 2 days),
loops over the samples, formats start/end/stage/source, and appends TSV lines
to iCloud Drive/Shortcuts/SiriLogs/sleep-samples.txt. The Mac's
scripts/sleep_report.py --tsv then turns it into a last-night report.

HealthKit actions are iOS-only and the filter schema is version-sensitive;
this shortcut is structurally verified but MUST be tested on the iPhone. If it
doesn't import or finds no samples, fall back to Health -> Export All Health
Data and `sleep_report.py --health-export export.zip`.
"""
from __future__ import annotations

import re
import subprocess
import uuid
from pathlib import Path

try:
    from shortcutkit import Shortcut, actions, ref, repeat_item, text
except ImportError as exc:  # pragma: no cover
    raise SystemExit("缺少 shortcutkit：请先运行 pip install shortcutkit==3.2.0") from exc

HERE = Path(__file__).resolve().parent
OUT = HERE / "睡眠导出.shortcut"


def remap_uuids(obj, variant: str):
    mapping: dict[str, str] = {}

    def repl(match):
        old = match.group(0).lower()
        if old not in mapping:
            mapping[old] = str(
                uuid.uuid5(uuid.NAMESPACE_URL, f"homepod:sleep:{variant}:{len(mapping)}")
            ).upper()
        return mapping[old]

    def walk(value):
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, str):
            return re.sub(
                r"[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}",
                repl,
                value,
            )
        return value

    return walk(obj)


def sleep_filter() -> dict:
    # Shape from viticci/shortcuts-playground HEALTHKIT.md:
    # Type is Sleep, Start Date is in the last 2 days (operator 1001, days unit 16).
    return {
        "Value": {
            "WFActionParameterFilterPrefix": 1,
            "WFContentPredicateBoundedDate": False,
            "WFActionParameterFilterTemplates": [
                {
                    "Bounded": True,
                    "Operator": 4,
                    "Property": "Type",
                    "Removable": False,
                    "Values": {
                        "Enumeration": {
                            "Value": "Sleep",
                            "WFSerializationType": "WFStringSubstitutableState",
                        }
                    },
                },
                {
                    "Bounded": True,
                    "Operator": 1001,
                    "Property": "Start Date",
                    "Removable": False,
                    "Values": {"Number": "2", "Unit": 16},
                },
            ],
        },
        "WFSerializationType": "WFContentPredicateTableTemplate",
    }


def out_att(action: dict, output_name: str) -> dict:
    """Attachment for a raw action whose output name shortcutkit can't infer.

    Signing rejects ActionOutput tokens with a null OutputName (Apple returns
    HTTP 400), so Health/Get-Details outputs need explicit names.
    """
    return {
        "WFSerializationType": "WFTextTokenAttachment",
        "Value": {
            "Type": "ActionOutput",
            "OutputUUID": action["WFWorkflowActionParameters"]["UUID"],
            "OutputName": output_name,
        },
    }


def build() -> Path:
    s = Shortcut("睡眠导出", types=["QuickActions"], glyph=59826)
    find = s.action(
        actions.FILTER_HEALTH_QUANTITY,
        WFContentItemFilter=sleep_filter(),
        WFContentItemLimitEnabled=True,
        WFContentItemLimitNumber=300,
    )
    gid = s.repeat_each(out_att(find, "Health Samples"))
    start = s.action(
        actions.PROPERTIES_HEALTH_QUANTITY,
        WFInput=repeat_item(),
        WFContentItemPropertyName="Start Date",
    )
    end = s.action(
        actions.PROPERTIES_HEALTH_QUANTITY,
        WFInput=repeat_item(),
        WFContentItemPropertyName="End Date",
    )
    value = s.action(
        actions.PROPERTIES_HEALTH_QUANTITY,
        WFInput=repeat_item(),
        WFContentItemPropertyName="Value",
    )
    source = s.action(
        actions.PROPERTIES_HEALTH_QUANTITY,
        WFInput=repeat_item(),
        WFContentItemPropertyName="Source",
    )
    fstart = s.action(
        actions.FORMAT_DATE,
        WFDate=out_att(start, "Date"),
        WFDateFormatStyle="Custom",
        WFDateFormat="yyyy-MM-dd HH:mm:ss Z",
        WFISO8601IncludeTime=False,
        WFLocale="en_US_POSIX",
    )
    fend = s.action(
        actions.FORMAT_DATE,
        WFDate=out_att(end, "Date"),
        WFDateFormatStyle="Custom",
        WFDateFormat="yyyy-MM-dd HH:mm:ss Z",
        WFISO8601IncludeTime=False,
        WFLocale="en_US_POSIX",
    )
    line = s.action(
        actions.GETTEXT,
        WFTextActionText=text(
            ref(fstart),
            "|",
            ref(fend),
            "|",
            out_att(value, "Value"),
            "|",
            out_att(source, "Source"),
            "\n",
        ),
    )
    s.action(
        actions.FILE_APPEND,
        WFFilePath="/SiriLogs/sleep-samples.txt",
        WFInput=ref(line),
        WFAppendOnNewLine=True,
    )
    s.end_repeat_each(gid)
    s.action(
        actions.SHOWRESULT,
        Text="睡眠样本已导出到 iCloud/Shortcuts/SiriLogs/sleep-samples.txt。",
    )
    workflow = remap_uuids(s.to_plist(), "sleep-export")
    unsigned = OUT.with_name(".睡眠导出.unsigned.shortcut")
    unsigned.write_bytes(__import__("plistlib").dumps(workflow, fmt=__import__("plistlib").FMT_BINARY, sort_keys=False))
    proc = subprocess.run(
        ["/usr/bin/shortcuts", "sign", "--mode", "anyone", "--input", str(unsigned), "--output", str(OUT)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(f"sign failed: {proc.stderr}\n{proc.stdout}")
    unsigned.unlink()
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"built {path.name}: {path.stat().st_size} bytes")
