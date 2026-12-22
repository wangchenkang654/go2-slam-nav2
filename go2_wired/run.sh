#!/usr/bin/env bash
set -eo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/env.sh"
export GO2_MODE="${1:-help}" GO2_SCAN="${GO2_SCAN:-project}"
case "$GO2_MODE" in
  save)
    mkdir -p maps/original
    name="go2_$(date +%Y%m%d_%H%M%S)_$$"
    prefix="$ROOT/maps/original/$name"
    ros2 run nav2_map_server map_saver_cli -t /map -f "$prefix" --fmt pgm --free 0.19 --occ 0.65 --ros-args -p save_map_timeout:=12.0
    test -s "$prefix.yaml" && test -s "$prefix.pgm" || exit 1
    python3 -B grid.py "$prefix.yaml"
    echo "Saved: $ROOT/maps/$name.yaml";exit 0;;
  probe) export ROS_DOMAIN_ID=0;exec python3 -B probe.py;;
  map|nav) ;;
  *) echo 'bash run.sh map | save | nav /absolute/path/map.yaml | probe';exit 2;;
esac
if ! ip -4 addr show eth0 | grep -q '192.168.123.222/24' || [[ $(cat /sys/class/net/eth0/carrier) != 1 ]]; then
    echo 'WSL eth0 未就绪。请检查 Go2Wired 网线与 WSL 临时 IP，参见使用手册。'; exit 3
fi
[[ "$GO2_SCAN" == filtered || "$GO2_SCAN" == project ]] || exit 4
exec 9>runtime/session.lock
flock -n 9 || { echo '已有本项目会话，请先 Ctrl+C 退出。';exit 5; }
if [[ $GO2_MODE == nav ]]; then
    map="${2:-$(ls -t "$ROOT"/maps/go2_*.yaml 2>/dev/null | head -1 || true)}"
    [[ -f "$map" ]] || { echo '缺少地图，请先保存。';exit 6; }
    export GO2_MAP="$(realpath "$map")"
    python3 -c 'import yaml,os,pathlib; p=pathlib.Path(os.environ["GO2_MAP"]); assert (p.parent/yaml.safe_load(p.read_text())["image"]).is_file(),"map image missing"'
    echo "Map: $GO2_MAP"
fi
python3 -B config.py
if [[ ${GO2_RVIZ:-1} == 1 && ${GO2_WSLG_FIX:-1} == 1 ]]; then
    python3 -B rviz_fix.py
    export AMENT_PREFIX_PATH="$ROOT/runtime/graphics:$AMENT_PREFIX_PATH"
fi
echo "DDS: eth0/0 -> lo/42 | $GO2_MODE | $GO2_SCAN | 仅本地规划，实机速度输出关闭"
exec ros2 launch "$ROOT/wired.launch.py"
