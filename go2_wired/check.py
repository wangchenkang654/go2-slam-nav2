"""Verify actual messages in local domain. No action goals, no motion output."""
import math,time,sys
import rclpy
from rclpy.qos import QoSProfile,DurabilityPolicy,qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2,LaserScan
from nav_msgs.msg import Odometry,OccupancyGrid
from geometry_msgs.msg import PoseWithCovarianceStamped
from tf2_msgs.msg import TFMessage
rclpy.init(domain_id=42)
n=rclpy.create_node('local_observer')
got={}
def cb(k,m):
    if k in got:return
    if isinstance(m,TFMessage):
        for tr in m.transforms:
            key=tr.header.frame_id+'->'+tr.child_frame_id
            if key not in got:
                print(key,tr.transform.translation,flush=True)
                got[key]=1
        return
    head=m.header.frame_id
    if isinstance(m,PointCloud2):x=m.width*m.height
    elif isinstance(m,LaserScan):x=sum(math.isfinite(r) and m.range_min<=r<=m.range_max for r in m.ranges)
    elif isinstance(m,OccupancyGrid):
        ar=m.data
        print('dimensions',m.info.width,m.info.height,m.info.resolution,'free',ar.count(0),'occupied',ar.count(100),'unknown',ar.count(-1))
        x=len(ar)-ar.count(-1)
    else:x=m.pose.pose
    if not x:return
    print(k,head,x,flush=True);got[k]=1
latched=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
subs={'/point_cloud2':PointCloud2,'/scan':LaserScan,'/odom':Odometry,'/map':OccupancyGrid,'/tf':TFMessage}
if 'nav' in sys.argv:subs.update({'/amcl_pose':PoseWithCovarianceStamped,'/local_costmap/costmap':OccupancyGrid,'/global_costmap/costmap':OccupancyGrid})
for k,t in subs.items():
    n.create_subscription(t,k,lambda m,k=k:cb(k,m),latched if t in [OccupancyGrid,PoseWithCovarianceStamped] else qos_profile_sensor_data)
need=(set(subs)-{'/tf'})|{'odom->base_link','map->odom'}
end=time.monotonic()+20
while time.monotonic()<end and not need.issubset(got):rclpy.spin_once(n,timeout_sec=.1)
print('missing',sorted(need-set(got)))
print('robot API publishers in local domain',n.count_publishers('/api/sport/request'))
n.destroy_node();rclpy.shutdown()
sys.exit(int(not need.issubset(got)))
