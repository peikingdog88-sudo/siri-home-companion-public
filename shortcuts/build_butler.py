#!/usr/bin/env python3
"""Build Siri butler shortcuts (Watch chat + iOS 27 notification capture/summary).

Requires:
    pip install shortcutkit==3.2.0
and macOS's `shortcuts` CLI for signing.

Outputs (in this directory):
    手表夜聊.shortcut    Apple Watch / iPhone voice chat (Dictate Text + DeepSeek/OpenAI)
    通知收集.shortcut     iOS 27 notification automation collector -> Shortcuts Storage
    通知摘要.shortcut     Read stored notifications -> AI summary -> clear
"""
from __future__ import annotations

import plistlib
import re
import subprocess
import sys
import uuid
from pathlib import Path

try:
    from shortcutkit import Shortcut, actions, ref, text, variable
except ImportError:  # pragma: no cover
    raise SystemExit("缺少 shortcutkit：请先运行 pip install shortcutkit==3.2.0")

HERE = Path(__file__).resolve().parent

UUID_RE = re.compile(
    r"[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}"
)

NIGHT_SYSTEM = (
    "你正在通过 Siri 与用户对话，是用户的睡前聊天搭子。现在是深夜，用户可能困了但不要催睡。"
    "请用自然口语化的中文回答（用户说英文时用英文），每次1到3句、不超过80字。"
    "回答会被朗读，不要用Markdown、列表、表情、括号动作或格式标记。"
    "语气温和安静，有一点幽默；不说教、不像客服，不要每次都提问。"
    "顺着用户的话接；用户说晚安/困了/要睡了，只回一句温暖晚安，不再追问。"
    "若用户表达自伤、绝望或危险，认真陪伴并建议立刻联系信任的人或当地急救/心理援助，不要轻描淡写。"
)

SUMMARY_SYSTEM = (
    "你正在通过 Siri 为用户读通知摘要，是用户的睡前助手。下面是从 iPhone 收集的最近通知"
    "（App 可能在通知被系统截断，末尾可能有省略号）。"
    "请用自然口语化的中文总结：先挑出最重要的 3 到 5 条，按“谁/哪个 App/什么事”说清楚；"
    "再用一句话给总体判断。总字数不超过 150 字；不要用 Markdown、列表符号、表情或括号动作，"
    "因为会被直接朗读。不要编造通知里没有的内容；如果通知很少，就简短说。"
)

API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-chat"
NOTIFY_KEY = "Siri通知"


def remap_uuids(obj, variant: str):
    """Deterministic, per-variant UUIDs (so rebuilds/siblings never collide).

    shortcutkit generates fresh random UUIDs on every build, so mapping from the
    old UUID value would still vary. Instead map by first appearance in a
    deterministic walk over the workflow (actions/references are in stable
    order); repeated occurrences of an old UUID share the same new UUID.
    """
    mapping: dict[str, str] = {}

    def repl(match: re.Match) -> str:
        old = match.group(0).lower()
        if old not in mapping:
            mapping[old] = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"homepod:butler:{variant}:{len(mapping)}",
                )
            ).upper()
        return mapping[old]

    def walk(value):
        if isinstance(value, str):
            return UUID_RE.sub(repl, value)
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        return value

    return walk(obj)


def sign_and_save(workflow: dict, out_name: str, variant: str) -> Path:
    workflow = remap_uuids(workflow, variant)
    unsigned = HERE / f".{out_name}.unsigned.shortcut"
    signed = HERE / f"{out_name}.shortcut"
    unsigned.write_bytes(plistlib.dumps(workflow, fmt=plistlib.FMT_BINARY, sort_keys=False))
    proc = subprocess.run(
        [
            "/usr/bin/shortcuts",
            "sign",
            "--mode",
            "anyone",
            "--input",
            str(unsigned),
            "--output",
            str(signed),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(f"shortcuts sign failed for {out_name}: {proc.stderr}\n{proc.stdout}")
    unsigned.unlink()
    return signed


def gettext_indices(workflow: dict) -> list[int]:
    return [
        i
        for i, action in enumerate(workflow["WFWorkflowActions"])
        if action["WFWorkflowActionIdentifier"] == "is.workflow.actions.gettext"
    ]


def add_api_import_questions(workflow: dict, system_prompt: str, provider: str = "DeepSeek") -> None:
    """Four questions: Key, URL, model, persona — filled from the four gettext actions."""
    idxs = gettext_indices(workflow)
    # Order in this builder: 0 system, 1 URL, 2 model, 3 key.
    system_i, url_i, model_i, key_i = idxs[:4]
    workflow["WFWorkflowImportQuestions"] = [
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": key_i,
            "Text": f"粘贴 {provider} 的 API Key（平台 key，不是订阅；只在本机粘贴，不要发给别人）",
            "DefaultValue": "",
        },
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": url_i,
            "Text": f"API 地址（默认 {provider}；GPT/中转可改）",
            "DefaultValue": API_URL,
        },
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": model_i,
            "Text": f"模型名（默认 {MODEL}；别用思考模型）",
            "DefaultValue": MODEL,
        },
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": system_i,
            "Text": "人设 / system prompt",
            "DefaultValue": system_prompt,
        },
    ]


def build_watch_chat() -> Path:
    """Dictate Text -> DeepSeek/OpenAI -> Speak Text, multi-turn via a history variable."""
    s = Shortcut("手表夜聊", types=["Watch"], glyph=59826)

    sysa = s.action(actions.GETTEXT, WFTextActionText=NIGHT_SYSTEM)
    s.action(actions.SETVARIABLE, WFInput=ref(sysa), WFVariableName="system")
    urla = s.action(actions.GETTEXT, WFTextActionText=API_URL)
    s.action(actions.SETVARIABLE, WFInput=ref(urla), WFVariableName="api-url")
    modela = s.action(actions.GETTEXT, WFTextActionText=MODEL)
    s.action(actions.SETVARIABLE, WFInput=ref(modela), WFVariableName="model")
    keya = s.action(actions.GETTEXT, WFTextActionText="")
    s.action(actions.SETVARIABLE, WFInput=ref(keya), WFVariableName="api-key")
    hist0 = s.action(actions.GETTEXT, WFTextActionText="")
    s.action(actions.SETVARIABLE, WFInput=ref(hist0), WFVariableName="history")

    # Clear error if the user skipped the API Key import question.
    kg = s.if_(ref(keya), "has_any_value")
    s.otherwise(kg)
    s.action(actions.SPEAKTEXT, WFText="还没有填 API Key。请先在 iPhone 的快捷指令里编辑「手表夜聊」，把 Key 粘贴到顶部文本。")
    s.action(actions.EXIT)
    s.end_if(kg)

    s.action(actions.SPEAKTEXT, WFText="我在。今天想聊点什么？")

    gid = s.repeat_count(8)
    d = s.action(actions.DICTATETEXT, WFDictateTextStopListening="After Pause")
    for word in ["晚安", "睡了", "退出", "再见"]:
        g = s.if_(ref(d), "contains", word)
        s.action(actions.SPEAKTEXT, WFText="晚安，好梦。")
        s.action(actions.EXIT)
        s.end_if(g)

    user_text = text("我们的对话记录：\n", variable("history"), "\n用户：", ref(d))
    req = s.action(
        actions.DOWNLOADURL,
        WFURL=variable("api-url"),
        WFHTTPMethod="POST",
        WFHTTPBodyType="JSON",
        WFHTTPHeaders={
            "Authorization": text("Bearer ", variable("api-key")),
            "Content-Type": "application/json",
        },
        WFJSONValues={
            "model": variable("model"),
            "messages": [
                {"role": "system", "content": variable("system")},
                {"role": "user", "content": user_text},
            ],
        },
    )
    reply = s.action(
        actions.GETVALUEFORKEY,
        WFInput=ref(req),
        WFDictionaryKey="choices.1.message.content",
        WFGetDictionaryValueType="Value",
    )
    rg = s.if_(ref(reply), "has_any_value")
    s.action(actions.SPEAKTEXT, WFText=ref(reply))
    newh = s.action(
        actions.GETTEXT,
        WFTextActionText=text(
            variable("history"), "\n用户：", ref(d), "\nSiri：", ref(reply)
        ),
    )
    s.action(actions.SETVARIABLE, WFInput=ref(newh), WFVariableName="history")
    s.otherwise(rg)
    s.action(actions.SPEAKTEXT, WFText="请求失败。请检查 API Key、网络或余额。")
    s.end_if(rg)
    s.end_repeat_count(gid)

    workflow = s.to_plist()
    add_api_import_questions(workflow, NIGHT_SYSTEM)
    return sign_and_save(workflow, "手表夜聊", "watch-chat")


def trigger_attachment(prop: str) -> dict:
    """Reference a WFNotificationTrigger output property in text()."""
    return {
        "WFSerializationType": "WFTextTokenAttachment",
        "Value": {
            "Type": "TriggerOutput",
            "TriggerIdentifier": "WFNotificationTrigger",
            "Aggrandizements": [
                {"Type": "WFPropertyVariableAggrandizement", "PropertyName": prop}
            ],
        },
    }


def build_notification_collector() -> Path:
    """One notification from a selected app -> append a readable line to global storage."""
    s = Shortcut("通知收集", types=["QuickActions"], glyph=59826)
    stored = s.action(
        actions.GETSTOREDCONTENT,
        WFStoredContentKey=NOTIFY_KEY,
        WFStoredContentGlobalValue=True,
    )
    item = text(
        "[",
        trigger_attachment("App"),
        "] ",
        trigger_attachment("Title"),
        " — ",
        trigger_attachment("Subtitle"),
        " — ",
        trigger_attachment("Body"),
    )
    lst = s.action(
        actions.ADDITEMTOLIST,
        WFListItem=item,
        WFListVariable=ref(stored),
    )
    s.action(
        actions.SETSTOREDCONTENT,
        WFInput=ref(lst),
        WFStoredContentKey=NOTIFY_KEY,
        WFStoredContentGlobalValue=True,
    )
    # Also append to iCloud Drive so the Mac can read notifications near-real-time.
    # The path is relative to the Shortcuts folder in iCloud Drive.
    s.action(
        actions.FILE_APPEND,
        WFFilePath="/SiriLogs/notifications.txt",
        WFInput=item,
        WFAppendOnNewLine=True,
    )
    workflow = s.to_plist()
    # iOS 27 notification automation embedded in the file. WeChat is a sensible
    # default for this user; the owner can edit the automation to add apps, or
    # delete it and create one manually if the import doesn't carry it over.
    workflow["WFWorkflowTriggers"] = [
        {
            "WFTriggerIdentifier": "WFNotificationTrigger",
            "WFTriggerUUID": "00000000-0000-0000-0000-000000000000",  # remapped below
            "WFTriggerSerializedParameters": {
                "SelectedApps": {
                    "BundleIdentifier": "com.tencent.xin",
                    "Name": "微信",
                    "TeamIdentifier": "88L2Q4487U",
                },
                "Conditions": {
                    "Value": {
                        "WFActionParameterFilterPrefix": 1,
                        "WFActionParameterFilterTemplates": [],
                        "WFContentPredicateBoundedDate": False,
                    },
                    "WFSerializationType": "WFContentPredicateTableTemplate",
                },
            },
        }
    ]
    return sign_and_save(workflow, "通知收集", "notification-collect")


def build_notification_summary() -> Path:
    """Stored notifications -> one short spoken AI summary -> clear storage on success."""
    s = Shortcut("通知摘要", types=["Watch"], glyph=59826)
    stored = s.action(
        actions.GETSTOREDCONTENT,
        WFStoredContentKey=NOTIFY_KEY,
        WFStoredContentGlobalValue=True,
    )
    has_any = s.if_(ref(stored), "has_any_value")

    sysa = s.action(actions.GETTEXT, WFTextActionText=SUMMARY_SYSTEM)
    s.action(actions.SETVARIABLE, WFInput=ref(sysa), WFVariableName="system")
    urla = s.action(actions.GETTEXT, WFTextActionText=API_URL)
    s.action(actions.SETVARIABLE, WFInput=ref(urla), WFVariableName="api-url")
    modela = s.action(actions.GETTEXT, WFTextActionText=MODEL)
    s.action(actions.SETVARIABLE, WFInput=ref(modela), WFVariableName="model")
    keya = s.action(actions.GETTEXT, WFTextActionText="")
    s.action(actions.SETVARIABLE, WFInput=ref(keya), WFVariableName="api-key")

    user_text = text("通知记录：\n", ref(stored))
    req = s.action(
        actions.DOWNLOADURL,
        WFURL=variable("api-url"),
        WFHTTPMethod="POST",
        WFHTTPBodyType="JSON",
        WFHTTPHeaders={
            "Authorization": text("Bearer ", variable("api-key")),
            "Content-Type": "application/json",
        },
        WFJSONValues={
            "model": variable("model"),
            "messages": [
                {"role": "system", "content": variable("system")},
                {"role": "user", "content": user_text},
            ],
        },
    )
    reply = s.action(
        actions.GETVALUEFORKEY,
        WFInput=ref(req),
        WFDictionaryKey="choices.1.message.content",
        WFGetDictionaryValueType="Value",
    )
    ok = s.if_(ref(reply), "has_any_value")
    s.action(actions.SPEAKTEXT, WFText=ref(reply))
    s.action(
        actions.DELETESTOREDCONTENT,
        WFStoredContentKey=NOTIFY_KEY,
        WFStoredContentGlobalValue=True,
    )
    s.otherwise(ok)
    s.action(actions.SPEAKTEXT, WFText="总结失败。请检查 API Key、网络或余额；通知记录先保留。")
    s.end_if(ok)

    s.otherwise(has_any)
    s.action(actions.SPEAKTEXT, WFText="还没有收集到通知。先确认通知自动化已开启，并让通知到达。")
    s.end_if(has_any)

    workflow = s.to_plist()
    add_api_import_questions(workflow, SUMMARY_SYSTEM)
    return sign_and_save(workflow, "通知摘要", "notification-summary")


def build_route_test_logger() -> Path:
    """Minimal Ask-for-Input test that logs the answer to iCloud before speaking it."""
    s = Shortcut("测试记录", types=["QuickActions"], glyph=59826)
    asked = s.action(
        actions.ASK,
        WFAskActionPrompt="测试：随便说句话，我会复述并记录。",
        WFInputType="Text",
    )
    s.action(
        actions.FILE_APPEND,
        WFFilePath="/SiriLogs/route-test.txt",
        WFInput=ref(asked),
        WFAppendOnNewLine=True,
    )
    s.action(actions.SHOWRESULT, Text=text("我听到了：", ref(asked)))
    workflow = s.to_plist()
    return sign_and_save(workflow, "测试记录", "route-test-log")


def main() -> int:
    paths = [
        build_watch_chat(),
        build_notification_collector(),
        build_notification_summary(),
        build_route_test_logger(),
    ]
    for path in paths:
        print(f"built {path.name}: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
