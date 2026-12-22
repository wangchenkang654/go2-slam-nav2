"""Read-only Unitree publisher, timestamp and sample check."""
import time, collections
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2, LaserScan
from nav_msgs.msg import Odometry,OccupancyGrid
from geometry_msgs.msg import PoseStamped
from tf2_msgs.msg import TFMessage
from unitree_go.msg import SportModeState
from std_msgs.msg import Bool
import numpy as np
rclpy.init()
n=rclpy.create_node('go2_wired_observe')
stats=collections.defaultdict(list)
def receive(k,m):
    a=stats[k]
    if not a:
        print(k, end=' ')
        if hasattr(m,'header'):
            s=m.header.stamp
            print(m.header.frame_id, 'age',round(time.time()-s.sec-s.nanosec*1e-9,3),end=' ')
        if isinstance(m, PointCloud2):
            print(m.width,m.height,[(x.name,x.offset,x.datatype) for x in m.fields],end=' ')
            for f in m.fields:
                if f.name in ['x','y','z'] and f.datatype==7 and m.width:
                    ar=np.ndarray((m.height,m.width),dtype='<f4',buffer=m.data,offset=f.offset,strides=(m.row_step,m.point_step))
                    print(f.name,np.round(np.nanpercentile(ar,[2,50,98]),2),end=' ')
        if isinstance(m,Odometry): print(m.child_frame_id,m.pose.pose,m.twist.twist,end=' ')
        if isinstance(m,PoseStamped): print(m.pose,end=' ')
        if isinstance(m,LaserScan):print(len(m.ranges),m.range_min,m.range_max,end=' ')
        if isinstance(m,TFMessage):print([(t.header.frame_id,t.child_frame_id) for t in m.transforms],end=' ')
        if isinstance(m,Bool):print(m.data,end=' ')
        print(flush=True)
    a.append(time.monotonic())
topics={'/utlidar/cloud':PointCloud2,'/utlidar/cloud_base':PointCloud2,'/utlidar/cloud_deskewed':PointCloud2,'/utlidar/robot_pose':PoseStamped,'/utlidar/robot_odom':Odometry,'/odom':Odometry,'/scan_filtered':LaserScan,'/map':OccupancyGrid,'/tf':TFMessage,'/lf/sportmodestate':SportModeState,'/safety_stop_active':Bool}
for k,t in topics.items(): n.create_subscription(t,k,lambda m,k=k:receive(k,m),qos_profile_sensor_data)
end=time.monotonic()+9
while time.monotonic()<end:rclpy.spin_once(n,timeout_sec=.1)
for k in list(topics)+['/cmd_vel_nav','/cmd_vel_safe','/api/sport/request','/goal_pose','/web/manual_active']:
    a=stats[k]
    print(k,len(a),round((len(a)-1)/(a[-1]-a[0]),1) if len(a)>1 else '-', 'pub',[(x.node_name,x.qos_profile.reliability.name) for x in n.get_publishers_info_by_topic(k)], 'sub',[x.node_name for x in n.get_subscriptions_info_by_topic(k) if x.node_name!='go2_wired_observe'][:10])
n.destroy_node()
rclpy.shutdown()
