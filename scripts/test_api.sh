#!/bin/bash
# 在 Mac 上快速验证 DeepSeek / OpenAI API Key 和网络。
# 用法:
#   DEEPSEEK_API_KEY=sk-... ./test_api.sh deepseek "用一句话介绍你自己"
#   OPENAI_API_KEY=sk-... ./test_api.sh openai "用一句话介绍你自己"
# 可选:
#   DEEPSEEK_MODEL=deepseek-chat  OPENAI_MODEL=gpt-5.2
#   HTTPS_PROXY=http://127.0.0.1:7890  ./test_api.sh openai "..."   # 国内访问 OpenAI 通常需要代理
#
# 说明：Key 写入临时 curl 配置文件（权限 600），不放在命令行参数里，避免被 ps 看到；
# 脚本不会把 Key 写到日志里。这个脚本只验证 Key/网络/模型，不验证快捷指令的完整多轮/人设。
set -euo pipefail

PROVIDER="${1:-deepseek}"
PROMPT="${2:-用一句话跟我打个招呼}"

case "$PROVIDER" in
  deepseek)
    URL="${DEEPSEEK_BASE_URL:-https://api.deepseek.com/v1/chat/completions}"
    KEY="${DEEPSEEK_API_KEY:-}"
    MODEL="${DEEPSEEK_MODEL:-deepseek-chat}"
    ;;
  openai)
    URL="${OPENAI_BASE_URL:-https://api.openai.com/v1/chat/completions}"
    KEY="${OPENAI_API_KEY:-}"
    MODEL="${OPENAI_MODEL:-gpt-5.2}"
    ;;
  *)
    echo "用法: $0 [deepseek|openai] [prompt]" >&2; exit 2
    ;;
esac

if [ -z "$KEY" ]; then
  UP=$(echo "$PROVIDER" | tr '[:lower:]' '[:upper:]')
  echo "未设置 ${UP}_API_KEY。示例：" >&2
  echo "  ${UP}_API_KEY=sk-... $0 $PROVIDER \"你好\"" >&2
  exit 2
fi

case "$KEY" in
  *\"*|*\\*)
    echo "Key 含引号/反斜杠，无法安全写入 curl 配置；请检查 Key 是否复制完整。" >&2
    exit 2
    ;;
esac

WORK=$(mktemp -d "${TMPDIR:-/tmp}/homepod_api.XXXXXX")
chmod 700 "$WORK"
trap 'rm -rf "$WORK"' EXIT
BODY="$WORK/body.json"
CFG="$WORK/curl.cfg"

python3 - "$MODEL" "$PROMPT" > "$BODY" <<'PY'
import json, sys
model, prompt = sys.argv[1], sys.argv[2]
print(json.dumps({
    "model": model,
    "messages": [
        {"role": "system", "content": "请用一两句口语化的中文回答。"},
        {"role": "user", "content": prompt},
    ],
}, ensure_ascii=False))
PY

printf 'header = "Authorization: Bearer %s"\nheader = "Content-Type: application/json"\n' "$KEY" > "$CFG"
chmod 600 "$CFG"

echo "POST $URL  (model=$MODEL)"
RESP=$(curl -sS --max-time 90 -K "$CFG" -w '\nHTTP_STATUS:%{http_code}\n' \
  -d @"$BODY" "$URL") || {
    echo "curl 失败：检查网络/代理/域名是否可达。" >&2
    exit 1
  }
STATUS=$(echo "$RESP" | sed -n 's/^HTTP_STATUS://p' | tail -1)
RESP_BODY=$(echo "$RESP" | sed '/^HTTP_STATUS:/d')
echo "HTTP $STATUS"
if command -v jq >/dev/null 2>&1; then
  echo "$RESP_BODY" | jq -r '.choices[0].message.content // .error.message // .' 2>/dev/null || echo "$RESP_BODY"
else
  echo "$RESP_BODY"
fi
[ "$STATUS" = "200" ] || exit 1
