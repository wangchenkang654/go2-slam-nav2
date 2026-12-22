"""Humble-only single Go2 wired overlay. No teleop or movement process."""
import os
from pathlib import Path
from launch import LaunchDescription
from launch.actions import ExecuteProcess,IncludeLaunchDescription,Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory as share

def generate_launch_description():
    root=Path(__file__).resolve().parent
    mode=os.environ['GO2_MODE']
    def include(pkg,name,**kwargs):
        return IncludeLaunchDescription(PythonLaunchDescriptionSource(str(Path(share(pkg))/'launch'/name)),launch_arguments=dict(use_sim_time='false',**kwargs).items())
    actions=[ExecuteProcess(cmd=['/usr/bin/python3','-B',str(root/'relay.py')],output='screen',on_exit=Shutdown(reason='measurement relay exited'))]
    if os.getenv('GO2_SCAN')=='project':
        actions.append(Node(package='pointcloud_to_laserscan',executable='pointcloud_to_laserscan_node',name='go2_pointcloud_to_laserscan',output='screen',
            remappings=[('cloud_in','/point_cloud2'),('scan','/scan')],
            parameters=[dict(target_frame='base_link',min_height=-0.08,max_height=0.55,angle_min=-3.14159,angle_max=3.14159,angle_increment=0.00872665,range_min=0.45,range_max=12.0,scan_time=0.067,use_inf=True,concurrency_level=1)]))
    if mode=='map':
        actions.append(include('slam_toolbox','online_async_launch.py',slam_params_file=str(root/'runtime/slam.yaml')))
    elif mode=='nav':
        args=dict(autostart='true',use_composition='False',params_file=str(root/'runtime/nav.yaml'))
        actions.append(include('nav2_bringup','localization_launch.py',map=os.environ['GO2_MAP'],**args))
        actions.append(include('nav2_bringup','navigation_launch.py',**args))
    else:raise ValueError(mode)
    if os.getenv('GO2_RVIZ','1')=='1':
        actions.append(Node(package='rviz2',executable='rviz2',name='go2_rviz',arguments=['-d',str(root/'runtime/go2.rviz')],output='screen'))
    return LaunchDescription(actions)
