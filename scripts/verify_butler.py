#!/usr/bin/env python3
"""Verify Siri butler shortcuts (Watch chat + notification collector/summary).

Run after `shortcuts/build_butler.py`. Reuses the AEA1 unpacker in
verify_shortcuts.py; no shortcuts are imported or run.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_shortcuts import ROOT, unpack  # noqa: E402

SHORTCUTS = ROOT / "shortcuts"
FORBIDDEN = {
    "is.workflow.actions.file.append",
    "is.workflow.actions.openurl",
    "is.workflow.actions.setclipboard",
}


def balance_errors(actions: list[dict]) -> list[str]:
    errors: list[str] = []
    stack: list[int] = []
    for i, action in enumerate(actions):
        mode = action["WFWorkflowActionParameters"].get("WFControlFlowMode")
        if mode == 0:
            stack.append(i)
        elif mode == 2:
            if not stack:
                errors.append(f"unmatched end at {i}")
            else:
                stack.pop()
    if stack:
        errors.append(f"unclosed blocks at {stack}")
    return errors


def texts_by_action(actions: list[dict]) -> dict[int, str]:
    return {
        i: a["WFWorkflowActionParameters"].get("WFTextActionText", "")
        for i, a in enumerate(actions)
        if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.gettext"
    }


def check_watch(workflow: dict) -> list[str]:
    errors: list[str] = []
    actions = workflow["WFWorkflowActions"]
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]
    if len(actions) != 44:
        errors.append(f"expected 44 actions, got {len(actions)}")
    if "Watch" not in workflow.get("WFWorkflowTypes", []):
        errors.append("WFWorkflowTypes does not include Watch")
    errors += balance_errors(actions)
    if any(i in FORBIDDEN for i in ids):
        errors.append("forbidden action present")
    for needed in (
        "is.workflow.actions.dictatetext",
        "is.workflow.actions.downloadurl",
        "is.workflow.actions.getvalueforkey",
        "is.workflow.actions.speaktext",
        "is.workflow.actions.repeat.count",
        "is.workflow.actions.exit",
    ):
        if needed not in ids:
            errors.append(f"missing {needed}")
    if "is.workflow.actions.showresult" in ids:
        errors.append("Watch chat should use Speak Text, not Show Result")

    iq = workflow.get("WFWorkflowImportQuestions", [])
    if len(iq) != 4:
        errors.append(f"expected 4 import questions, got {len(iq)}")
    for q in iq:
        idx = q["ActionIndex"]
        if actions[idx]["WFWorkflowActionIdentifier"] != "is.workflow.actions.gettext":
            errors.append(f"import question {idx} is not gettext")
    texts = texts_by_action(actions)
    if not any(v == "" for v in texts.values()):
        errors.append("API key gettext action is not blank")
    if "https://api.deepseek.com/v1/chat/completions" not in texts.values():
        errors.append("DeepSeek URL default missing")
    if "deepseek-chat" not in texts.values():
        errors.append("deepseek-chat default missing")
    if not any("通过 Siri" in v for v in texts.values()):
        errors.append("persona missing")

    # History text and reply must be wired; check the JSON messages field exists.
    dl = next(a for a in actions if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.downloadurl")
    body = str(dl["WFWorkflowActionParameters"].get("WFJSONValues", ""))
    for key in ("model", "messages", "role", "content", "system", "user"):
        if key not in body:
            errors.append(f"request JSON missing {key}")
    headers = str(dl["WFWorkflowActionParameters"].get("WFHTTPHeaders", ""))
    if "Authorization" not in headers or "api-key" not in headers:
        errors.append("Authorization header not wired to api-key")
    return errors


def check_collector(workflow: dict) -> list[str]:
    errors: list[str] = []
    actions = workflow["WFWorkflowActions"]
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]
    if len(actions) != 4:
        errors.append(f"expected 4 actions, got {len(actions)}")
    expected = [
        "is.workflow.actions.getstoredcontent",
        "is.workflow.actions.additemtolist",
        "is.workflow.actions.setstoredcontent",
        "is.workflow.actions.file.append",
    ]
    if ids != expected:
        errors.append(f"unexpected action list: {ids}")
    triggers = workflow.get("WFWorkflowTriggers") or []
    if len(triggers) != 1 or triggers[0].get("WFTriggerIdentifier") != "WFNotificationTrigger":
        errors.append("WFNotificationTrigger not embedded/preserved")
    else:
        params = triggers[0].get("WFTriggerSerializedParameters", {})
        if "SelectedApps" not in params:
            errors.append("trigger has no SelectedApps")
    item = str(actions[1]["WFWorkflowActionParameters"].get("WFListItem", ""))
    for prop in ("App", "Title", "Subtitle", "Body"):
        if f"'{prop}'" not in item and f'"{prop}"' not in item:
            errors.append(f"notification item missing property {prop}")
    if "Siri通知" not in str(actions[0]["WFWorkflowActionParameters"]):
        errors.append("storage key mismatch")
    if "/SiriLogs/notifications.txt" not in str(actions[3]["WFWorkflowActionParameters"].get("WFFilePath", "")):
        errors.append("iCloud notification log path missing")
    return errors


def check_route_test(workflow: dict) -> list[str]:
    errors: list[str] = []
    actions = workflow["WFWorkflowActions"]
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]
    if len(actions) != 3:
        errors.append(f"expected 3 actions, got {len(actions)}")
    expected = [
        "is.workflow.actions.ask",
        "is.workflow.actions.file.append",
        "is.workflow.actions.showresult",
    ]
    if ids != expected:
        errors.append(f"unexpected action list: {ids}")
    if "/SiriLogs/route-test.txt" not in str(actions[1]["WFWorkflowActionParameters"].get("WFFilePath", "")):
        errors.append("iCloud route-test log path missing")
    return errors


def check_summary(workflow: dict) -> list[str]:
    errors: list[str] = []
    actions = workflow["WFWorkflowActions"]
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]
    if len(actions) != 21:
        errors.append(f"expected 21 actions, got {len(actions)}")
    errors += balance_errors(actions)
    if any(i in FORBIDDEN for i in ids):
        errors.append("forbidden action present")
    for needed in (
        "is.workflow.actions.getstoredcontent",
        "is.workflow.actions.downloadurl",
        "is.workflow.actions.getvalueforkey",
        "is.workflow.actions.speaktext",
        "is.workflow.actions.deletestoredcontent",
    ):
        if needed not in ids:
            errors.append(f"missing {needed}")
    iq = workflow.get("WFWorkflowImportQuestions", [])
    if len(iq) != 4:
        errors.append(f"expected 4 import questions, got {len(iq)}")
    for q in iq:
        idx = q["ActionIndex"]
        if actions[idx]["WFWorkflowActionIdentifier"] != "is.workflow.actions.gettext":
            errors.append(f"import question {idx} is not gettext")
    texts = texts_by_action(actions)
    if not any(v == "" for v in texts.values()):
        errors.append("API key gettext action is not blank")
    if "deepseek-chat" not in texts.values():
        errors.append("deepseek-chat default missing")
    dl = next(a for a in actions if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.downloadurl")
    if "Authorization" not in str(dl["WFWorkflowActionParameters"].get("WFHTTPHeaders", "")):
        errors.append("Authorization header missing")
    if "Siri通知" not in str(actions[0]["WFWorkflowActionParameters"]):
        errors.append("storage key mismatch")
    return errors


def main() -> int:
    specs = {
        "手表夜聊": check_watch,
        "通知收集": check_collector,
        "通知摘要": check_summary,
        "测试记录": check_route_test,
    }
    failures = 0
    with tempfile.TemporaryDirectory(prefix="homepod-butler-") as tmp:
        for name, checker in specs.items():
            path = SHORTCUTS / f"{name}.shortcut"
            work = Path(tmp) / name
            work.mkdir()
            try:
                workflow = unpack(path, work)
                errors = checker(workflow)
            except Exception as exc:  # noqa: BLE001
                errors = [f"unpack/parse failed: {exc}"]
            if errors:
                failures += 1
                print(f"FAIL {name}:")
                for error in errors:
                    print(f"  - {error}")
            else:
                print(f"OK   {name}")
    if failures:
        print(f"\n{failures} butler shortcut(s) failed")
        return 1
    print("\nAll Siri butler shortcuts passed structural checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
