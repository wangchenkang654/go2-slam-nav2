#!/usr/bin/env bash
set -eo pipefail
source "$(dirname "$0")/env.sh"
export MAKEFLAGS=-j3 CMAKE_BUILD_PARALLEL_LEVEL=3
colcon --log-base "$ROOT/logs/build" build --base-paths "$SDK/go2_interfaces" "$SDK/go2_robot_sdk" --packages-select go2_interfaces go2_robot_sdk --executor sequential --cmake-args -DBUILD_TESTING=OFF 2>&1 | tee logs/build.log
