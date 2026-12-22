#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SDK="$ROOT/../go2_ros2_sdk"
cd "$ROOT" || return 1
export TMPDIR="$ROOT/tmp" ROS_HOME="$ROOT/runtime/ros" ROS_LOG_DIR="$ROOT/logs" XDG_CACHE_HOME="$ROOT/runtime/cache" COLCON_HOME="$ROOT/runtime/colcon" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR" "$ROS_HOME" "$ROS_LOG_DIR" "$XDG_CACHE_HOME" "$COLCON_HOME" maps runtime
source /opt/ros/humble/setup.bash
source "${UNITREE_ROS2:-$HOME/unitree/unitree_ros2-master}"/cyclonedds_ws/install/local_setup.bash
if [[ -e "$ROOT/install/local_setup.bash" ]]; then source "$ROOT/install/local_setup.bash"; fi
P="$ROOT/deps/opt/ros/humble"
export AMENT_PREFIX_PATH="$P:$AMENT_PREFIX_PATH" LD_LIBRARY_PATH="$P/lib:$LD_LIBRARY_PATH"
export CONN_TYPE=cyclonedds RMW_IMPLEMENTATION=rmw_cyclonedds_cpp ROS_DOMAIN_ID=42 ROS_LOCALHOST_ONLY=0
export CYCLONEDDS_URI="file://$ROOT/dds.xml" ROBOT_IP=192.168.123.18
export PATH="/usr/bin:/bin:$PATH"
