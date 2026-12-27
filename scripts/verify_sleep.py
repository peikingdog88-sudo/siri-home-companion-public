#!/usr/bin/env python3
"""Verify 睡眠导出.shortcut structurally (no import, no HealthKit run)."""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_shortcuts import ROOT, unpack  # noqa: E402

PATH = ROOT / "shortcuts" / "睡眠导出.shortcut"


def walk_strings(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)
    elif isinstance(obj, str):
        yield obj


def main() -> int:
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="sleep-verify-") as tmp:
        wf = unpack(PATH, Path(tmp))
    actions = wf["WFWorkflowActions"]
    params = [a["WFWorkflowActionParameters"] for a in actions]
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]
    if len(actions) != 12:
        errors.append(f"expected 12 actions, got {len(actions)}")
    expected = [
        "is.workflow.actions.filter.health.quantity",
        "is.workflow.actions.repeat.each",
        "is.workflow.actions.properties.health.quantity",
        "is.workflow.actions.properties.health.quantity",
        "is.workflow.actions.properties.health.quantity",
        "is.workflow.actions.properties.health.quantity",
        "is.workflow.actions.format.date",
        "is.workflow.actions.format.date",
        "is.workflow.actions.gettext",
        "is.workflow.actions.file.append",
        "is.workflow.actions.repeat.each",
        "is.workflow.actions.showresult",
    ]
    if ids != expected:
        errors.append(f"unexpected actions: {ids}")
    # Apple's signer returns HTTP 400 when an ActionOutput token has a null
    # OutputName; Health/Get-Details outputs need explicit names.
    uuids = {p.get("UUID") for p in params if p.get("UUID")}
    def scan(obj):
        if isinstance(obj, dict):
            if obj.get("Type") == "ActionOutput":
                if not obj.get("OutputName"):
                    errors.append("ActionOutput with null OutputName")
                if obj.get("OutputUUID") not in uuids:
                    errors.append("ActionOutput references unknown UUID")
            for v in obj.values():
                scan(v)
        elif isinstance(obj, list):
            for v in obj:
                scan(v)
    scan(wf)
    # filter shape
    flt = params[0].get("WFContentItemFilter", {}).get("Value", {})
    rows = flt.get("WFActionParameterFilterTemplates", [])
    if not any(r.get("Property") == "Type" and r.get("Values", {}).get("Enumeration", {}).get("Value") == "Sleep" for r in rows):
        errors.append("Sleep type filter missing")
    if not any(r.get("Property") == "Start Date" and r.get("Operator") == 1001 for r in rows):
        errors.append("Start Date in the last N days filter missing")
    if "/SiriLogs/sleep-samples.txt" not in str(params[9].get("WFFilePath")):
        errors.append("TSV file path missing")
    if params[9].get("WFAppendOnNewLine") is not True:
        errors.append("append newline flag missing")
    if wf.get("WFWorkflowImportQuestions"):
        errors.append("sleep exporter should have no import questions")
    if errors:
        print("FAIL 睡眠导出:")
        for e in errors:
            print("  -", e)
        return 1
    print("OK   睡眠导出: 12 actions; filter/repeat/format/append verified (needs on-device test)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
