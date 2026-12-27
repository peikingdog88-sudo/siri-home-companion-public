#!/bin/bash
# 检查这台 Mac 能不能在局域网里看到/连上 HomePod。
# 用法: ./check_homepod.sh [HomePod 名称，默认 HomePod；也可以传主机名 homepod.local]
set -u

NAME="${1:-HomePod}"
echo "== 1. Bonjour (mDNS) 发现 =="
dns-sd -B _airplay._tcp local. 2>/dev/null & p=$!; sleep 2; kill $p 2>/dev/null
wait 2>/dev/null || true

echo
echo "== 2. 解析名称: $NAME =="
dns-sd -L "$NAME" _airplay._tcp local. 2>/dev/null & p=$!; sleep 2.5; kill $p 2>/dev/null
wait 2>/dev/null || true

HOST=""
# 名称 -> 主机名映射（按需修改）
case "$NAME" in
  HomePod|homepod|homepod.local) HOST="homepod.local" ;;
  *.local) HOST="$NAME" ;;
  *) HOST="$NAME.local" ;;
esac

IP=$(dns-sd -G v4 "$HOST" 2>/dev/null & p=$!; sleep 2; kill $p 2>/dev/null; wait 2>/dev/null) || true
echo "解析输出:"
echo "$IP" | sed -n '1,12p'

echo
echo "== 3. 本机网络 =="
echo "默认路由:"; route -n get default 2>/dev/null | grep -E 'gateway|interface' || true
LOCAL_IP=$(ipconfig getifaddr en0 2>/dev/null || true)
echo "en0 地址: ${LOCAL_IP:-未知}"
SUBNET=$(echo "${LOCAL_IP:-<mac-ip>}" | awk -F. '{print $1"."$2"."$3}')
echo "网段: ${SUBNET}.0/24"
echo "网关 ping:"; GW=$(route -n get default 2>/dev/null | awk '/gateway:/{print $2}'); ping -c 1 -W 1500 "${GW:-${SUBNET}.1}" >/dev/null 2>&1 && echo OK || echo FAIL

echo
echo "== 4. 直连 HomePod（若解析到 IP） =="
RESOLVED=$(echo "$IP" | grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}' | tail -1)
if [ -n "${RESOLVED:-}" ]; then
  echo "IP: $RESOLVED"
  ping -c 2 -W 1500 "$RESOLVED" 2>&1 | tail -3
  for port in 7000 80 443 49153; do
    printf 'tcp/%s: ' "$port"
    nc -vz -G 2 "$RESOLVED" "$port" 2>&1 | tail -1
  done
  echo "AirPlay /info:"
  curl -sS --max-time 3 -D - "http://$RESOLVED:7000/info" -o /dev/null 2>&1 | head -3
else
  echo "未解析到 IPv4；HomePod 可能离线，或 mDNS 缓存/网络异常。"
fi

echo
echo "== 5. ARP 邻居 =="
arp -an | grep "${SUBNET}\." || true

echo
echo "== 6. 同网段其他 ARP 主机（最多 5 个，排除网关/本机） =="
COUNT=0
for ip in $(arp -an | grep -oE "${SUBNET}\.[0-9]+" | sort -u | grep -vE "^(${SUBNET}\.(1|255))$" | grep -v "^${LOCAL_IP:-none}$"); do
  [ "$COUNT" -ge 5 ] && break
  COUNT=$((COUNT + 1))
  printf '%-16s ' "$ip"
  ping -c 1 -W 1000 -q "$ip" >/dev/null 2>&1 && echo OK || echo FAIL
done
[ "$COUNT" -eq 0 ] && echo "（没有可对比的邻居）"

cat <<'EOF'

判读:
- 能解析 + ping/tcp 7000 通：Mac 与 HomePod 在同一可达网络。
- 能解析但 ping/tcp 都不通，且第 6 步同网段其他主机也 FAIL：更像/可能是 Mac 连的 Wi-Fi 开了客户端隔离/是访客网络，
  或者 HomePod 离线但 mDNS 缓存还没过期。先确认 HomePod 通电、iPhone 能 AirPlay 到它，再把 Mac 连到同一个 Wi-Fi。
- 完全解析不到：HomePod 离线；或 Mac 在另一个网络。
- HomePod 的 mDNS 记录可能来自缓存；最终以“iPhone 能不能 AirPlay 到它”为准。
EOF
