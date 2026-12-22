"""Only incoming robot measurements cross DDS domains. Never create a robot velocity publisher here."""
import os, time, math
import rclpy
from rclpy.context import Context
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import PointCloud2, LaserScan
from tf2_msgs.msg import TFMessage

def main():
    assert os.environ['CONN_TYPE']=='cyclonedds' and os.environ['ROS_DOMAIN_ID']=='42'
    incoming=Context()
    rclpy.init(context=incoming,domain_id=0)
    rclpy.init(domain_id=42)
    rx=rclpy.create_node('go2_measurement_reader',context=incoming,enable_rosout=False,start_parameter_services=False)
    local=rclpy.create_node('go2_measurements')
    od=local.create_publisher(Odometry,'/odom',10)
    tf=local.create_publisher(TFMessage,'/tf',50)
    cloud=local.create_publisher(PointCloud2,'/point_cloud2',qos_profile_sensor_data)
    scan=local.create_publisher(LaserScan,'/scan',10)
    seen={}
    def stamp(k,m):
        # Device clock differs from WSL. Keep the original header in domain 0.
        now=local.get_clock().now()
        if k not in seen:
            print('received',k,m.header.frame_id,flush=True)
        seen[k]=time.monotonic()
        m.header.stamp=now.to_msg()
    def on_odom(m):
        if (m.header.frame_id,m.child_frame_id)!=('odom','base_link'):return
        p=m.pose.pose.position
        q=m.pose.pose.orientation
        if not all(map(math.isfinite,(p.x,p.y,q.w,q.x,q.y,q.z))) or abs(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z-1)>.05:return
        if time.monotonic()-seen.get('odom',0)<.023:return
        yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
        p.z=0.;q.x=q.y=0.;q.w=math.cos(yaw/2);q.z=math.sin(yaw/2)
        stamp('odom',m)
        t=TransformStamped()
        t.header=m.header;t.child_frame_id=m.child_frame_id
        t.transform.translation.x=p.x;t.transform.translation.y=p.y
        t.transform.rotation=q
        tf.publish(TFMessage(transforms=[t]))
        od.publish(m)
    def on_cloud(m):
        if m.header.frame_id!='base_link' or not m.width:return
        stamp('cloud',m)
        cloud.publish(m)
    def on_scan(m):
        if m.header.frame_id!='base_link' or len(m.ranges)<8 or not any(math.isfinite(r) and m.range_min<=r<=m.range_max for r in m.ranges):return
        stamp('scan',m)
        scan.publish(m)
    def check():
        for k in required:
            if time.monotonic()-seen.get(k,0)>2:
                print('NO FRESH DATA:',k,flush=True)
    required=['odom','cloud']
    rx.create_subscription(Odometry,'/utlidar/robot_odom',on_odom,qos_profile_sensor_data)
    rx.create_subscription(PointCloud2,'/utlidar/cloud_base',on_cloud,qos_profile_sensor_data)
    if os.getenv('GO2_SCAN','filtered')=='filtered':
        required.append('scan')
        rx.create_subscription(LaserScan,'/scan_filtered',on_scan,qos_profile_sensor_data)
    rx.create_timer(5.,check)
    ex=rclpy.executors.SingleThreadedExecutor(context=incoming)
    ex.add_node(rx)
    try:
        while rclpy.ok() and incoming.ok():
            ex.spin_once(timeout_sec=.2)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):
        pass
    finally:
        ex.shutdown();rx.destroy_node();local.destroy_node()
        incoming.try_shutdown()
        rclpy.try_shutdown()
if __name__=='__main__':main()
