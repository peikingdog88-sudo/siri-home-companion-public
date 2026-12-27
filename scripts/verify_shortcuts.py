#!/usr/bin/env python3
"""Verify the built .shortcut files without importing them.

Works on macOS 27: uses the system `aea`, `aa`, `openssl` tools to unpack the
AEA1-signed shortcuts into their workflow plists, then checks the pieces that
matter for this project (counts, control flow, import questions, key check,
Show Result vs Speak Text, self-reference, no iCloud logging/clipboard/openurl).

Usage:
    python3 scripts/verify_shortcuts.py
"""
from __future__ import annotations

import plistlib
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHORTCUTS = ROOT / "shortcuts"

EXPECTED = {
    "夜聊": {
        "actions": 99,
        "url": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-chat",
        "speak_text": False,
    },
    "夜聊GPT": {
        "actions": 99,
        "url": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-5.2",
        "speak_text": False,
    },
    "夜聊朗读": {
        "actions": 99,
        "url": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-chat",
        "speak_text": True,
    },
    "夜聊GPT朗读": {
        "actions": 99,
        "url": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-5.2",
        "speak_text": True,
    },
    "夜聊记录": {
        "actions": 101,
        "url": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-chat",
        "speak_text": False,
        "log": True,
    },
    "夜聊GPT记录": {
        "actions": 101,
        "url": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-5.2",
        "speak_text": False,
        "log": True,
    },
    "路由测试": {"actions": 2, "speak_text": False},
}

FORBIDDEN = {
    "is.workflow.actions.file.append",
    "is.workflow.actions.openurl",
    "is.workflow.actions.setclipboard",
    "is.workflow.actions.url",
}


def unpack(path: Path, work: Path) -> dict:
    data = path.read_bytes()
    if data[:4] != b"AEA1":
        raise AssertionError(f"{path.name}: not AEA1")
    meta_len = struct.unpack("<I", data[8:12])[0]
    meta = plistlib.loads(data[12 : 12 + meta_len])
    leaf = bytes(meta["SigningCertificateChain"][0])
    leaf_path = work / "leaf.der"
    leaf_path.write_bytes(leaf)
    pem = subprocess.run(
        ["/usr/bin/openssl", "x509", "-inform", "DER", "-in", str(leaf_path), "-pubkey", "-noout"],
        check=True,
        capture_output=True,
    ).stdout
    pub_path = work / "pub.pem"
    pub_path.write_bytes(pem)
    aar = work / "payload.aar"
    subprocess.run(
        ["/usr/bin/aea", "decrypt", "-i", str(path), "-o", str(aar), "-sign-pub", str(pub_path)],
        check=True,
        capture_output=True,
    )
    extracted = work / "extracted"
    extracted.mkdir()
    subprocess.run(
        ["/usr/bin/aa", "extract", "-i", str(aar), "-d", str(extracted)],
        check=True,
        capture_output=True,
    )
    wflows = list(extracted.glob("*.wflow"))
    assert len(wflows) == 1, f"{path.name}: expected one .wflow, got {wflows}"
    return plistlib.loads(wflows[0].read_bytes())


def check(name: str, expected: dict, workflow: dict) -> list[str]:
    errors: list[str] = []
    actions = workflow["WFWorkflowActions"]
    params = [a["WFWorkflowActionParameters"] for a in actions]
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]

    if len(actions) != expected["actions"]:
        errors.append(f"action count {len(actions)} != {expected['actions']}")

    # Control flow balance.
    stack = []
    for i, action in enumerate(actions):
        mode = action["WFWorkflowActionParameters"].get("WFControlFlowMode")
        if mode == 0:
            stack.append(i)
        elif mode == 2:
            if not stack:
                errors.append(f"unmatched end-if at action {i}")
            else:
                stack.pop()
    if stack:
        errors.append(f"unclosed control-flow blocks at {stack}")

    forbidden = set(FORBIDDEN)
    if expected.get("log"):
        forbidden.discard("is.workflow.actions.file.append")
    if any(i in forbidden for i in ids):
        errors.append("forbidden action still present")

    if expected["actions"] in (99, 101):
        if len(workflow.get("WFWorkflowImportQuestions", [])) != 4:
            errors.append("expected 4 import questions")
        for q in workflow.get("WFWorkflowImportQuestions", []):
            idx = q["ActionIndex"]
            if actions[idx]["WFWorkflowActionIdentifier"] != "is.workflow.actions.gettext":
                errors.append(f"import question {idx} does not point at gettext")
        if workflow["WFWorkflowImportQuestions"][0]["ActionIndex"] != 7:
            errors.append("API key import question is not action 7")

        # API key check: WFCondition 100 (has any value), no stray 'sk-' literal.
        key_conditions = [
            p
            for a, p in zip(actions, params)
            if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.conditional"
            and "api-key" in str(p.get("WFInput", ""))
        ]
        if not key_conditions:
            errors.append("API-key conditional not found")
        for p in key_conditions:
            if p.get("WFCondition") != 100:
                errors.append(f"API-key condition is {p.get('WFCondition')}, expected 100")
            if "WFConditionalActionString" in p:
                errors.append("API-key condition still carries a comparison literal")

        if params[7].get("WFTextActionText") != "":
            errors.append("API key text is not blank")
        if params[2].get("WFTextActionText") != expected["url"]:
            errors.append("API URL default mismatch")
        if params[5].get("WFTextActionText") != expected["model"]:
            errors.append("model default mismatch")

        self_refs = [
            p.get("WFWorkflowName")
            for a, p in zip(actions, params)
            if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.runworkflow"
        ]
        if self_refs != [name]:
            errors.append(f"self-reference {self_refs} != [{name}]")

        has_show = "is.workflow.actions.showresult" in ids
        has_speak = "is.workflow.actions.speaktext" in ids
        if has_speak != expected["speak_text"]:
            errors.append(f"speaktext={has_speak}, expected {expected['speak_text']}")
        if has_show != (not expected["speak_text"]):
            errors.append(f"showresult={has_show}, expected {not expected['speak_text']}")

        if "ChatGPT-log" in str(workflow) or "github.com/Yue-Yang" in str(workflow):
            errors.append("stale iCloud log / GitHub string present")
        if expected.get("log"):
            appends = [
                p
                for a, p in zip(actions, params)
                if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.file.append"
            ]
            if len(appends) != 1:
                errors.append(f"expected 1 iCloud append, got {len(appends)}")
            else:
                if appends[0].get("WFFilePath") != "/SiriLogs/chat.txt":
                    errors.append("unexpected chat log path")
                text_before = " ".join(
                    str(p.get("WFTextActionText", ""))
                    for a, p in zip(actions, params)
                    if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.gettext"
                )
                for var in ("user-input", "chatgpt-output"):
                    if var not in text_before:
                        errors.append(f"log text missing variable {var}")
    else:
        if len(workflow.get("WFWorkflowImportQuestions", [])) != 0:
            errors.append("test shortcut should have no import questions")
        if ids != ["is.workflow.actions.ask", "is.workflow.actions.showresult"]:
            errors.append(f"test shortcut actions are {ids}")
        ask_uuid = params[0].get("UUID")
        token = params[1].get("Text", {}).get("Value", {})
        refs = list(token.get("attachmentsByRange", {}).values())
        if not refs or refs[0].get("OutputUUID") != ask_uuid:
            errors.append("test shortcut does not reference Ask for Input output")

    return errors


def main() -> int:
    failures = 0
    with tempfile.TemporaryDirectory(prefix="homepod-verify-") as tmp:
        for name, expected in EXPECTED.items():
            path = SHORTCUTS / f"{name}.shortcut"
            if not path.exists():
                print(f"FAIL {name}: missing {path}")
                failures += 1
                continue
            work = Path(tmp) / name
            work.mkdir()
            try:
                workflow = unpack(path, work)
                errors = check(name, expected, workflow)
            except Exception as exc:  # noqa: BLE001 - report all failures
                errors = [f"unpack/parse failed: {exc}"]
            if errors:
                failures += 1
                print(f"FAIL {name}:")
                for e in errors:
                    print(f"  - {e}")
            else:
                print(f"OK   {name}: {expected['actions']} actions")
    if failures:
        print(f"\n{failures} shortcut(s) failed")
        return 1
    print("\nAll shortcuts passed structural checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
