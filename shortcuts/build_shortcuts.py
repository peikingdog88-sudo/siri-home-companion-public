#!/usr/bin/env python3
"""Build the 夜聊 HomePod shortcuts from the MIT-licensed ChatGPT-Siri 1.3.1 workflow.

Usage:
    python3 build_shortcuts.py

Requires macOS's `shortcuts` CLI for signing. The source workflow plist is kept
in ./source so the build is content-reproducible and auditable. Signatures and
the test shortcut's random Ask-for-Input UUID naturally differ per run; the
five shortcuts' actions/import questions are otherwise deterministic.
"""
from __future__ import annotations

import copy
import plistlib
import re
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source" / "ChatGPT-Siri-1.3.1.workflow.plist"
OUT_DIR = HERE

UUID_RE = re.compile(
    r"[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}"
)


def remap_uuids(obj, variant: str):
    """Deterministically give every variant its own internal UUIDs.

    Upstream copies share action UUIDs, GroupingIdentifiers and the self
    workflowIdentifier. Shortcuts imports usually scope them per workflow, but
    unique IDs avoid any cross-talk when both 夜聊 and 夜聊GPT are installed
    (and make "新聊天" self-reference unambiguous).
    """
    mapping: dict[str, str] = {}

    def repl(match: re.Match) -> str:
        old = match.group(0).lower()
        if old not in mapping:
            mapping[old] = str(
                uuid.uuid5(uuid.NAMESPACE_URL, f"homepod:{variant}:{old}")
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

# ---------------------------------------------------------------------------
# Shared voice-first bedtime persona.
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "你正在通过 Siri 与用户对话，是用户的睡前聊天搭子。现在是深夜，用户可能已经困了，"
    "但不要催他睡觉。请用自然、口语化的中文回答（用户说英文时用英文），"
    "每次一般 1–3 句、不超过 80 个字，除非用户明确要求展开。"
    "你的回答会被 HomePod 直接朗读，所以不要用 Markdown、列表、表情符号、"
    "括号动作或任何格式标记，也不要说“作为一个 AI”之类的话。"
    "语气温和、安静、有一点幽默；不要说教，不要像客服，不要每次都提问，"
    "最多在合适时轻轻问一句。顺着用户的话接下去：想倾诉就认真听，"
    "问具体问题就直接回答。如果用户说晚安、困了或要睡了，"
    "只回一句温暖的晚安，不再追问。如果用户表达自伤、绝望或处于危险中，"
    "认真陪伴，并建议立刻联系信任的人或当地急救／心理援助，不要轻描淡写。"
)

EXIT_COMMANDS = [
    "晚安",
    "晚安啦",
    "我睡了",
    "我要睡了",
    "睡觉了",
    "不聊了",
    "退出聊天",
    "退出",
    "再见",
    "拜拜",
]
NEW_CHAT_COMMANDS = ["新聊天", "重新开始"]

WELCOME_TEXT = "我在。今天想聊点什么？"
CONTINUE_TEXT = "嗯，我听着。"
EXIT_TEXT = "晚安，好梦。"
NEW_CHAT_TEXT = "好，我们重新开始。你想聊什么？"
ERROR_TITLE = "请求失败"
ERROR_MESSAGE = (
    "请检查 API Key、API 地址、模型是否匹配，以及网络／余额；"
    "如果还没填 Key，请打开这个快捷指令，在顶部的「API key」文本里粘贴。"
)

# Action indices in the upstream 117-action workflow.
A_COPYRIGHT = 0
A_API_URL = 2
A_MODEL = 5
A_API_KEY = 7
A_SYSTEM = 9
A_WELCOME = 11
A_CONTINUE = 13
A_EXIT_LIST = 15
A_EXIT_TEXT = 17
A_NEW_CHAT_LIST = 19
A_NEW_CHAT_TEXT = 21
A_ERROR_TITLE = 25
A_ERROR_MESSAGE = 27
A_SELF_REF = 58
# Upstream actions 90-105 parse token usage, write chat transcripts to
# iCloud Drive, and copy the reply to the clipboard. We remove the whole
# block: bedtime chats stay out of iCloud, and the shortcut no longer needs
# iCloud Drive just to speak a reply.
A_LOG_BLOCK_START = 90
A_LOG_BLOCK_END = 105  # inclusive


def set_text(actions: list, index: int, value: str) -> None:
    actions[index]["WFWorkflowActionParameters"]["WFTextActionText"] = value


def token_string(parts: list) -> dict:
    """Build a WFTextTokenString from literal strings and ("var", name) tuples."""
    string = ""
    ranges = {}
    pos = 0
    for part in parts:
        if isinstance(part, tuple) and part and part[0] == "var":
            ranges[f"{{{pos}, 1}}"] = {"VariableName": part[1], "Type": "Variable"}
            string += "\ufffc"
            pos += 1
        else:
            literal = str(part)
            string += literal
            pos += len(literal)
    return {
        "Value": {"string": string, "attachmentsByRange": ranges},
        "WFSerializationType": "WFTextTokenString",
    }


def chat_log_actions(out_name: str, path: str = "/SiriLogs/chat.txt") -> list[dict]:
    """Two actions appended after each reply: Text(用户/Siri) -> Append to iCloud file.

    The shortcut still runs on the iPhone/HomePod; iCloud Drive syncs the file
    to the Mac, where scripts/watch_siri_logs.py can read it.
    """
    text_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"homepod:chatlog:{out_name}:text")).upper()
    append_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"homepod:chatlog:{out_name}:append")).upper()
    token = token_string([
        "\n用户：", ("var", "user-input"),
        "\nSiri：", ("var", "chatgpt-output"),
        "\n",
    ])
    return [
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.gettext",
            "WFWorkflowActionParameters": {
                "UUID": text_uuid,
                "WFTextActionText": token,
            },
        },
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.file.append",
            "WFWorkflowActionParameters": {
                "UUID": append_uuid,
                "WFFilePath": path,
                "WFInput": {
                    "Value": {
                        "string": "\ufffc",
                        "attachmentsByRange": {
                            "{0, 1}": {
                                "OutputUUID": text_uuid,
                                "Type": "ActionOutput",
                                "OutputName": "Text",
                            }
                        },
                    },
                    "WFSerializationType": "WFTextTokenString",
                },
                "WFAppendOnNewLine": True,
            },
        },
    ]


def make_variant(
    *,
    name: str,
    api_url: str,
    model: str,
    provider_label: str,
    out_name: str,
    speak_text: bool = False,
    log_chat: bool = False,
) -> Path:
    workflow = plistlib.loads(SOURCE.read_bytes())
    actions = workflow["WFWorkflowActions"]

    # --- branding / defaults -------------------------------------------------
    set_text(
        actions,
        A_COPYRIGHT,
        "夜聊 1.0 · 基于 ChatGPT-Siri 1.3.1（MIT，Yue Yang）修改，"
        "用于 HomePod 睡前语音聊天。",
    )
    set_text(actions, A_API_URL, api_url)
    set_text(actions, A_MODEL, model)
    set_text(actions, A_API_KEY, "")  # user pastes key at import time
    set_text(actions, A_SYSTEM, SYSTEM_PROMPT)

    # --- spoken UI copy ------------------------------------------------------
    set_text(actions, A_WELCOME, WELCOME_TEXT)
    set_text(actions, A_CONTINUE, CONTINUE_TEXT)
    actions[A_EXIT_LIST]["WFWorkflowActionParameters"]["WFItems"] = list(EXIT_COMMANDS)
    set_text(actions, A_EXIT_TEXT, EXIT_TEXT)
    actions[A_NEW_CHAT_LIST]["WFWorkflowActionParameters"]["WFItems"] = list(
        NEW_CHAT_COMMANDS
    )
    set_text(actions, A_NEW_CHAT_TEXT, NEW_CHAT_TEXT)

    # --- clearer errors ------------------------------------------------------
    set_text(actions, A_ERROR_TITLE, ERROR_TITLE)
    set_text(actions, A_ERROR_MESSAGE, ERROR_MESSAGE)

    # Upstream's API-key check uses WFCondition 100 ("has any value") but also
    # carries a stray 'sk-' comparison literal, which does not apply to that
    # operator. Drop the literal so the check unambiguously means "non-empty",
    # allowing any OpenAI-compatible key (official or relay).
    for action in actions:
        params = action["WFWorkflowActionParameters"]
        if (
            action["WFWorkflowActionIdentifier"] == "is.workflow.actions.conditional"
            and params.get("WFCondition") == 100
            and params.get("WFConditionalActionString") == "sk-"
        ):
            params.pop("WFConditionalActionString", None)

    # --- self-reference used by "新聊天" ------------------------------------
    self_ref = actions[A_SELF_REF]["WFWorkflowActionParameters"]
    self_ref["WFWorkflowName"] = name
    if isinstance(self_ref.get("WFWorkflow"), dict):
        self_ref["WFWorkflow"]["workflowName"] = name

    # Drop the transcript/token-logging block (see constants above).
    del actions[A_LOG_BLOCK_START : A_LOG_BLOCK_END + 1]

    # The original error branch auto-opens the upstream GitHub page. For a
    # bedtime shortcut that is surprising, so drop those two actions.
    ids = [a["WFWorkflowActionIdentifier"] for a in actions]
    for ident in (
        "is.workflow.actions.openurl",
        "is.workflow.actions.url",
    ):
        while ident in ids:
            idx = ids.index(ident)
            del actions[idx]
            ids.pop(idx)

    # --- optional Speak Text fallback ----------------------------------------
    # Some HomePod/Siri versions show Show Result without reading it. Replace
    # both Show Result actions with explicit Speak Text, keeping the same text
    # token (ClawPod uses this pattern successfully on HomePod).
    if speak_text:
        for action in actions:
            if action["WFWorkflowActionIdentifier"] == "is.workflow.actions.showresult":
                params = action["WFWorkflowActionParameters"]
                token = params.pop("Text")
                action["WFWorkflowActionIdentifier"] = "is.workflow.actions.speaktext"
                params["WFText"] = token

    # --- optional per-turn iCloud transcript (for near-real-time reading) -----
    if log_chat:
        idx = next(
            i
            for i, a in enumerate(actions)
            if a["WFWorkflowActionIdentifier"] == "is.workflow.actions.setvariable"
            and a["WFWorkflowActionParameters"].get("WFVariableName") == "chatgpt-output-time"
        )
        actions[idx + 1 : idx + 1] = chat_log_actions(out_name)

    # --- import questions: only the four things a user may want to change ----
    workflow["WFWorkflowImportQuestions"] = [
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": A_API_KEY,
            "Text": (
                f"粘贴 {provider_label} 的 API Key"
                "（平台创建的密钥，不是 ChatGPT 订阅；可稍后在快捷指令里修改）"
            ),
            "DefaultValue": "",
        },
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": A_API_URL,
            "Text": (
                f"API 地址（默认 {provider_label}；使用其他 OpenAI 兼容服务时可改）"
            ),
            "DefaultValue": api_url,
        },
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": A_MODEL,
            "Text": f"模型名称（默认 {model}）",
            "DefaultValue": model,
        },
        {
            "ParameterKey": "WFTextActionText",
            "Category": "Parameter",
            "ActionIndex": A_SYSTEM,
            "Text": "人设 / system prompt（默认：Siri 的睡前聊天搭子）",
            "DefaultValue": SYSTEM_PROMPT,
        },
    ]

    # Give each variant deterministic, unique internal UUIDs so 夜聊 and
    # 夜聊GPT (and the Speak Text fallbacks) cannot cross-reference each other.
    workflow = remap_uuids(workflow, out_name)

    # Keep the shortcut name out of the workflow, but make sure no stale name
    # or old provider default remains in the visible copy.
    unsigned = OUT_DIR / f".{out_name}.unsigned.shortcut"
    signed = OUT_DIR / f"{out_name}.shortcut"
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
        raise SystemExit(f"shortcuts sign failed: {proc.stderr}\n{proc.stdout}")
    unsigned.unlink()
    return signed


def make_test_shortcut() -> Path:
    """A tiny no-network shortcut to validate HomePod shortcut routing.

    It asks for one spoken sentence and repeats it with Show Result, so it
    tests the same HomePod -> Siri -> Ask for Input -> Show Result path that
    the real shortcut uses before any API key or network is involved.
    """
    source = plistlib.loads(SOURCE.read_bytes())
    workflow = {
        k: copy.deepcopy(v)
        for k, v in source.items()
        if k not in ("WFWorkflowActions", "WFWorkflowImportQuestions")
    }
    # Deterministic so rebuilds are content-reproducible.
    ask_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, "homepod:test:ask-for-input")).upper()
    workflow["WFWorkflowActions"] = [
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.ask",
            "WFWorkflowActionParameters": {
                "UUID": ask_uuid,
                "WFInputType": "Text",
                "WFAskActionPrompt": "测试：随便说句话，我会复述一遍。",
            },
        },
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.showresult",
            "WFWorkflowActionParameters": {
                "Text": {
                    "Value": {
                        "string": "我听到了：￼",
                        "attachmentsByRange": {
                            "{5, 1}": {
                                "OutputUUID": ask_uuid,
                                "Type": "ActionOutput",
                                "OutputName": "请求输入",
                            }
                        },
                    },
                    "WFSerializationType": "WFTextTokenString",
                }
            },
        },
    ]
    workflow["WFWorkflowImportQuestions"] = []
    workflow["WFWorkflowHasShortcutInputVariables"] = False
    workflow["WFWorkflowOutputContentItemClasses"] = []
    workflow["WFWorkflowTypes"] = ["Watch", "ActionExtension", "QuickActions"]

    unsigned = OUT_DIR / ".路由测试.unsigned.shortcut"
    signed = OUT_DIR / "路由测试.shortcut"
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
        raise SystemExit(f"shortcuts sign failed: {proc.stderr}\n{proc.stdout}")
    unsigned.unlink()
    return signed


def main() -> int:
    test = make_test_shortcut()
    deepseek = make_variant(
        name="夜聊",
        api_url="https://api.deepseek.com/v1/chat/completions",
        model="deepseek-chat",
        provider_label="DeepSeek",
        out_name="夜聊",
    )
    gpt = make_variant(
        name="夜聊GPT",
        api_url="https://api.openai.com/v1/chat/completions",
        model="gpt-5.2",
        provider_label="OpenAI",
        out_name="夜聊GPT",
    )
    # Fallbacks for Siri/HomePod versions that show Show Result without reading it.
    deepseek_speak = make_variant(
        name="夜聊朗读",
        api_url="https://api.deepseek.com/v1/chat/completions",
        model="deepseek-chat",
        provider_label="DeepSeek",
        out_name="夜聊朗读",
        speak_text=True,
    )
    gpt_speak = make_variant(
        name="夜聊GPT朗读",
        api_url="https://api.openai.com/v1/chat/completions",
        model="gpt-5.2",
        provider_label="OpenAI",
        out_name="夜聊GPT朗读",
        speak_text=True,
    )
    # Logging variants: same as the main versions, plus one iCloud append per turn.
    deepseek_log = make_variant(
        name="夜聊记录",
        api_url="https://api.deepseek.com/v1/chat/completions",
        model="deepseek-chat",
        provider_label="DeepSeek",
        out_name="夜聊记录",
        log_chat=True,
    )
    gpt_log = make_variant(
        name="夜聊GPT记录",
        api_url="https://api.openai.com/v1/chat/completions",
        model="gpt-5.2",
        provider_label="OpenAI",
        out_name="夜聊GPT记录",
        log_chat=True,
    )
    for path in (test, deepseek, gpt, deepseek_speak, gpt_speak, deepseek_log, gpt_log):
        print(f"built {path.name}: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
