#!/usr/bin/env bash
set -eo pipefail
source "$(dirname "$0")/env.sh"
exec 9>runtime/session.lock
flock -n 9 || exit 5
export ROS_DOMAIN_ID=43
export CYCLONEDDS_URI='<CycloneDDS><Domain Id="43"><General><Interfaces><NetworkInterface name="lo"/></Interfaces><AllowMulticast>false</AllowMulticast></General><Discovery><ParticipantIndex>auto</ParticipantIndex><MaxAutoParticipantIndex>60</MaxAutoParticipantIndex><Peers><Peer Address="127.0.0.1"/></Peers></Discovery></Domain></CycloneDDS>'
python3 -B config.py
python3 -B test_nav.py fixture
timeout --foreground -s INT -k 10 115 ros2 launch nav2_bringup bringup_launch.py use_composition:=False autostart:=true use_sim_time:=false map:="$ROOT/runtime/synthetic.yaml" params_file:="$ROOT/runtime/synthetic-nav.yaml" >logs/synthetic-nav.log 2>&1 &
pid=$!
trap 'kill -INT "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
python3 -B -u test_nav.py 2>&1 | tee logs/synthetic-result.log
