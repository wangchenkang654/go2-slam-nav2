# 宇树 Go2 四足机器人建图与导航

在 Ubuntu 22.04 和 ROS 2 Humble 下，通过 CycloneDDS 接入 Go2 状态及 L1 点云，生成二维激光扫描，使用 slam_toolbox 建图、Nav2 定位和规划。

| 目录 | 用途 |
| --- | --- |
| [go2_wired](go2_wired/) | 本地有线接入与验证脚本。把机器人域的测量数据转发到本机域，在 RViz2 中查看地图、定位和路径 |
| [src](src/) | 上游的 7 个 ROS 2 包。包括驱动、机器人描述、TF、感知、建图、导航与运动桥 |
| [maps](maps/) | 上游示例地图。实际导航时请指定当前场地的地图 |

## 本地有线接入

`relay.py` 读取 DDS 域 0 的数据并在域 42 发布。`config.py` 生成运行参数，`wired.launch.py` 启动建图或导航。该路径不向真机转发运动命令。

1. 准备 ROS 2 Humble、CycloneDDS、Nav2、slam_toolbox、pointcloud_to_laserscan、RViz2、PyYAML 与 [unitree_ros2](https://github.com/unitreerobotics/unitree_ros2)。将 `UNITREE_ROS2` 指向包含已编译的 `cyclonedds_ws` 的目录。
2. 有线版单独依赖 [go2_ros2_sdk](https://github.com/abizovnuralem/go2_ros2_sdk)。在项目根目录执行以下命令，SDK 作为外部依赖单独管理。

```bash
git clone --recurse-submodules https://github.com/abizovnuralem/go2_ros2_sdk.git
git -C go2_ros2_sdk checkout b440609591a249e7bdd4bbc88e056a3660575447
git -C go2_ros2_sdk submodule update --init --recursive
cd go2_wired
bash build.sh
```

3. 核对 `dds.xml`、`env.sh`、`start.sh` 和 `run.sh` 中的网卡和网段。脚本按 WSL 的 eth0 编写，启动时可能询问是否临时设置网卡地址。确认接线及地址无冲突后，依次用 `bash start.sh probe` 检查数据、`bash start.sh map` 建图。在另一个终端进入同一目录执行 `bash start.sh save`。退出建图后用 `bash start.sh nav` 验证定位和路径。
4. `test_nav.sh` 使用合成地图验证 Nav2。`fetch.py`、`ranges.py`、`snapshot.py` 是早期取回 SDK 的辅助工具，依赖原下载缓存，常规构建无需执行。

## 上游工作空间

加载 ROS 2 和已编译的宇树消息包后，在根目录执行。依赖列表和保存地图的步骤见[上游说明](UPSTREAM.md)。

```bash
colcon build --base-paths src --symlink-install
source install/setup.bash
ros2 launch go2_core go2_start.launch.py use_slamtoolbox:=true
```

退出建图后，在相同环境中使用实际地图进行规划验证。保持运动桥关闭，先检查 TF、定位与路径。

```bash
ros2 launch go2_navigation2 go2_nav2.launch.py map:=/absolute/path/to/map.yaml enable_twist_bridge:=false
```

## 来源与范围

`src/`、示例地图、原说明与架构文档来自 [nuli-z/go2-slam-nav2 的对应版本](https://github.com/nuli-z/go2-slam-nav2/tree/ff9720044ed257942b2115375bdf9a0a01bf1b29)。本地 WSL 工作空间源码与该归档逐文件一致。`go2_wired/` 来自独立的本机部署目录，已调整启动路径。没有收录现场地图、运行日志、依赖下载缓存和生成文件。

本地上游归档未附根目录许可证。公开分发前请核对上游代码和模型资源的许可。
