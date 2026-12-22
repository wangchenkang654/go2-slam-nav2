#!/usr/bin/env bash
# Interactive only. Reapply the approved temporary WSL address if WSL was restarted.
set -eo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  save) exec bash run.sh save ;;
  map|nav|probe) ;;
  *) echo 'Use: bash start.sh map | save | nav [map.yaml] | probe';exit 2;;
esac
if ! ip -4 addr show eth0 | grep -q '192.168.123.222/24' || [[ $(cat /sys/class/net/eth0/carrier 2>/dev/null || true) != 1 ]];then
    if ip -4 -o addr show eth0 | grep -v '192.168.123.222/24' | grep -q 'inet ';then
        echo 'eth0 已有其他地址，停止自动处理。请核对 Windows 的 Go2Wired 和 WSL 地址。';exit 1
    fi
    read -rp '仅当 eth0 连接 Go2Wired 且 .222 空闲时继续。允许使用 sudo 启用 eth0 并临时配置 192.168.123.222/24？输入 YES 确认：' reply
    [[ "$reply" == YES ]] || exit 1
    sudo /usr/sbin/ip link set eth0 up multicast on
    sleep 2
    [[ $(cat /sys/class/net/eth0/carrier) == 1 ]] || { echo '没有物理链路';exit 1; }
    if ! ip -4 addr show eth0 | grep -q '192.168.123.222/24';then sudo /usr/sbin/ip addr add 192.168.123.222/24 dev eth0;fi
fi
exec bash run.sh "$@"
