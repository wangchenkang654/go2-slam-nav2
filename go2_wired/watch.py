"""Monitor map and TF coverage. No publishers or command requests."""
import time,math,rclpy
from collections import Counter
from nav_msgs.msg import OccupancyGrid,Odometry
from sensor_msgs.msg import LaserScan
from rclpy.qos import QoSProfile,DurabilityPolicy,qos_profile_sensor_data
rclpy.init(domain_id=42)
node=rclpy.create_node('mapping_progress')
pose=None;first=None;peak=0.;last={};alive=time.monotonic()
def mark(k):last[k]=time.monotonic()
def odom(m):
    global pose,first,peak
    mark('odom')
    v=m.pose.pose
    q=v.orientation
    pose=(round(v.position.x,2),round(v.position.y,2),round(math.degrees(2*math.atan2(q.z,q.w)),1))
    first=first or pose
    peak=max(peak,math.dist(first[:2],pose[:2]))
def scan(m):
    mark('scan')
    last['ranges']=sum(math.isfinite(r) and m.range_min<=r<=m.range_max for r in m.ranges)
def grid(m):
    mark('map')
    c=Counter(m.data)
    last['cells']=(m.info.width,m.info.height,len(m.data)-c[-1],c[100])
def tick():
    global alive
    now=time.monotonic()
    age={k:round(now-last[k],1) if k in last else None for k in ('scan','odom','map')}
    print(time.strftime('%H:%M:%S'),'age',age,'rays',last.get('ranges'),'odom',pose,'peak',round(peak,2),'w/h/known/walls',last.get('cells'),flush=True)
    if node.count_publishers('/odom') or node.count_publishers('/map'):alive=now
node.create_subscription(Odometry,'/odom',odom,qos_profile_sensor_data)
node.create_subscription(LaserScan,'/scan',scan,qos_profile_sensor_data)
node.create_subscription(OccupancyGrid,'/map',grid,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
node.create_timer(5.,tick)
try:
    while time.monotonic()-alive<25:rclpy.spin_once(node,timeout_sec=.5)
except KeyboardInterrupt:pass
node.destroy_node();rclpy.try_shutdown()
