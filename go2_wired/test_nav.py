"""Loopback-only ROS test. An artificial range sensor and unicycle fixture, no hardware or DDS gateway."""
import os,sys,time,math
from pathlib import Path
import numpy as np,yaml
import rclpy
from rclpy.action import ActionClient
from nav2_msgs.action import ComputePathToPose,NavigateToPose
from geometry_msgs.msg import PoseStamped,TransformStamped,Twist
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage
assert os.environ.get("ROS_DOMAIN_ID")=="43" and 'name="lo"' in os.environ['CYCLONEDDS_URI']
if 'fixture' in sys.argv:
    a=np.full((160,200),254,np.uint8)
    a[0,:]=a[-1,:]=a[:,0]=a[:,-1]=0
    # x: 1.4..2.0, y: -.55..+.55
    a[69:91,88:100]=0
    Path("runtime/synthetic.pgm").write_bytes(b'P5\n200 160\n255\n'+a.tobytes())
    Path("runtime/synthetic.yaml").write_text(yaml.safe_dump(dict(image='synthetic.pgm',resolution=.05,origin=[-3.,-4.,0.],mode='trinary',free_thresh=.19,occupied_thresh=.65,negate=0)))
    p=Path('runtime/nav.yaml')
    cfg=yaml.safe_load(p.read_text())
    cfg['amcl']['ros__parameters'].update(set_initial_pose=True)
    Path('runtime/synthetic-nav.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False))
    sys.exit(0)
rclpy.init(domain_id=43)
n=rclpy.create_node('synthetic_go2')
odom=n.create_publisher(Odometry,'/odom',10)
tf=n.create_publisher(TFMessage,'/tf',10)
sc=n.create_publisher(LaserScan,'/scan',10)
x=y=yaw=v=w=0.
last=time.monotonic()
lastvel=0.; moving=0
def cmd(m):
    global v,w,lastvel,moving
    v=m.linear.x;w=m.angular.z;lastvel=time.monotonic()
    moving+=int(abs(v)+abs(w)>.001)
n.create_subscription(Twist,'/cmd_vel',cmd,10)
def frame():
    global last,x,y,yaw
    now=time.monotonic();dt=min(.1,now-last);last=now
    if now-lastvel<.4:
        x+=v*math.cos(yaw)*dt;y+=v*math.sin(yaw)*dt;yaw+=w*dt
    o=Odometry()
    o.header.frame_id='odom';o.header.stamp=n.get_clock().now().to_msg()
    o.child_frame_id='base_link'
    p=o.pose.pose;p.position.x=x;p.position.y=y
    p.orientation.z=math.sin(yaw/2);p.orientation.w=math.cos(yaw/2)
    o.twist.twist.linear.x=v;o.twist.twist.angular.z=w
    t=TransformStamped();t.header=o.header;t.child_frame_id='base_link'
    t.transform.translation.x=x;t.transform.translation.y=y;t.transform.rotation=p.orientation
    tf.publish(TFMessage(transforms=[t]));odom.publish(o)
def laser():
    s=LaserScan();s.header.frame_id='base_link';s.header.stamp=n.get_clock().now().to_msg()
    s.angle_min=-math.pi;s.angle_increment=math.pi/180;s.angle_max=math.pi-s.angle_increment;s.range_min=.05;s.range_max=12.;s.scan_time=.1
    ang=np.arange(360)*math.pi/180-math.pi+yaw
    dx=np.cos(ang)+1e-12;dy=np.sin(ang)+1e-12
    rr=np.minimum(np.maximum((-2.95-x)/dx,(6.95-x)/dx),np.maximum((-3.95-y)/dy,(3.95-y)/dy))
    for xbound in [1.4,2.]:
        r=(xbound-x)/dx
        rr=np.where((r>0)&(r<rr)&(np.abs(y+r*dy)<=.55),r,rr)
    for ybound in [-.55,.55]:
        r=(ybound-y)/dy
        rr=np.where((r>0)&(r<rr)&(x+r*dx>=1.4)&(x+r*dx<=2),r,rr)
    s.ranges=rr.tolist();sc.publish(s)
n.create_timer(.025,frame);n.create_timer(.1,laser)
def until(ok,seconds):
    stop=time.monotonic()+seconds
    while not ok():
        assert time.monotonic()<stop,'ROS wait timed out'
        rclpy.spin_once(n,timeout_sec=.05)
def future(f,dt=12):
    until(f.done,dt);return f.result()
def goal(a,b):
    g=PoseStamped();g.header.frame_id='map';g.pose.position.x=a;g.pose.position.y=b;g.pose.orientation.w=1.
    return g
planner=ActionClient(n,ComputePathToPose,'/compute_path_to_pose')
drive=ActionClient(n,NavigateToPose,'/navigate_to_pose')
until(lambda:drive.server_is_ready() and planner.server_is_ready(),45)
start=time.monotonic();until(lambda:time.monotonic()>start+3,6)
req=ComputePathToPose.Goal();req.goal=goal(3.5,0.);req.planner_id='GridBased'
h=future(planner.send_goal_async(req));assert h.accepted
r=future(h.get_result_async());pts=[(p.pose.position.x,p.pose.position.y) for p in r.result.path.poses]
print('ComputePathToPose',r.status,'points',len(pts))
assert r.status==4 and len(pts)>2 and pts[-1][0]>3.2
gap=min(abs(b) for a,b in pts if 1.4<=a<=2.)
print('path lateral distance at obstacle',round(gap,3),'m')
assert gap>.55
Path('logs/synthetic-path.csv').write_text('x,y\n'+''.join(f'{a},{b}\n' for a,b in pts))
task=NavigateToPose.Goal();task.pose=goal(.85,0.)
h=future(drive.send_goal_async(task));assert h.accepted
result=future(h.get_result_async(),40)
print('NavigateToPose',result.status,'simulated pose',round(x,3),round(y,3),'nonzero cmd samples',moving)
assert result.status==4 and moving>0 and math.hypot(x-.85,y)<.32
n.destroy_node();rclpy.shutdown()
