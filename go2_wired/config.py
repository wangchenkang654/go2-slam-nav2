"""Load upstream parameter sets without modifying the SDK."""
from pathlib import Path
import os,yaml
root=Path(__file__).resolve().parent
sdk=root.parent/'go2_ros2_sdk'/'go2_robot_sdk'/'config'
out=root/'runtime'
def load(p):
    return yaml.safe_load(p.read_text())
def save(name,data):
    (out/name).write_text(yaml.safe_dump(data,sort_keys=False))
def generate():
    out.mkdir(exist_ok=True)
    slam=load(sdk/'mapper_params_online_async.yaml')
    p=slam['slam_toolbox']['ros__parameters']
    p.update(use_sim_time=False,map_update_interval=1.0,minimum_time_interval=.12,minimum_travel_distance=.10,minimum_travel_heading=.12,max_laser_range=12.0)
    p.pop('map_start_pose',None)
    p.update(min_laser_range=0.45 if os.getenv('GO2_SCAN')=='project' else 0.70,min_pass_through=1)
    save('slam.yaml',slam)
    nav=load(sdk/'nav2_params.yaml')
    defaults=load(Path('/opt/ros/humble/share/nav2_bringup/params/nav2_params.yaml'))
    for key in ['velocity_smoother','smoother_server']:
        nav.setdefault(key,defaults[key])
    def vp(k):return nav[k]['ros__parameters']
    for key,node in nav.items():
        if 'ros__parameters' in node:vp(key)['use_sim_time']=False
    vp('bt_navigator')['plugin_lib_names']=defaults['bt_navigator']['ros__parameters']['plugin_lib_names']
    vp('amcl').update(laser_max_range=12.0,scan_topic='/scan',min_particles=500,max_particles=2500,update_min_d=.1,update_min_a=.12)
    vp('controller_server').update(controller_frequency=10.)
    vp('planner_server')['GridBased']['tolerance']=0.2
    vp('controller_server')['FollowPath'].update(max_vel_x=.20,max_speed_xy=.20,max_vel_theta=.40,trans_stopped_velocity=.04,acc_lim_x=.35,decel_lim_x=-.5,vy_samples=1,acc_lim_theta=.8,decel_lim_theta=-.8)
    vp('velocity_smoother').update(max_velocity=[.20,0.,.40],min_velocity=[-.12,0.,-.40],max_accel=[.35,0.,.8],max_decel=[-.5,0.,-.8],velocity_timeout=.4)
    for name in ['global_costmap','local_costmap']:
        cost=nav[name][name]['ros__parameters']
        cost.update(use_sim_time=False,update_frequency=5.,publish_frequency=2.)
        cost['voxel_layer']['scan'].update(topic='/scan',obstacle_max_range=10.0,raytrace_max_range=11.5)
        if name.startswith('global'):
            for k in ('width','height','origin_x','origin_y'):cost.pop(k,None)
            cost['track_unknown_space']=True
        else:
            cost.update(width=6,height=6,plugins=['voxel_layer','inflation_layer'])
    save('nav.yaml',nav)
    ui=load(sdk/'single_robot_conf.rviz')
    vm=ui['Visualization Manager']
    vm['Global Options']['Fixed Frame']='map'
    vm['Displays']=[{'Class':'rviz_default_plugins/Grid','Name':'Grid','Enabled':True}]
    for cls,title,topic,qos in [('Map','Map','/map','Reliable'),('PointCloud2','Go2 LiDAR','/point_cloud2','Best Effort'),('LaserScan','Scan','/scan','Best Effort'),('Path','Global plan','/plan','Reliable'),('Path','Local path','/local_plan','Reliable'),('Map','Local costmap','/local_costmap/costmap','Reliable')]:
        item={'Class':'rviz_default_plugins/'+cls,'Name':title,'Enabled':True,'Topic':{'Value':topic,'Reliability Policy':qos,'Durability Policy':'Transient Local' if cls=='Map' else 'Volatile','History Policy':'Keep Last','Depth':5}}
        if title=='Local costmap':item.update({'Color Scheme':'costmap','Alpha':.55})
        if cls in ('PointCloud2','LaserScan'):item.update({'Style':'Points','Size (Pixels)':3,'Color Transformer':'FlatColor','Color':'255; 115; 0' if cls=='LaserScan' else '0; 175; 220'})
        vm['Displays'].append(item)
    vm['Displays'].append({'Class':'rviz_default_plugins/TF','Name':'TF','Enabled':True,'Marker Scale':.25})
    vm['Views']={'Current':{'Class':'rviz_default_plugins/TopDownOrtho','Scale':55,'Target Frame':'<Fixed Frame>'}}
    ui.pop('Window Geometry',None)
    ui['Panels']=[q for q in ui['Panels'] if q['Class']=='rviz_common/Displays' or (os.getenv('GO2_MODE')=='nav' and q['Class']=='nav2_rviz_plugins/Navigation 2')]
    if os.getenv('GO2_MODE')=='map':
        vm['Tools']=[t for t in vm['Tools'] if 'Goal' not in t['Class'] and 'InitialPose' not in t['Class']]
        vm['Displays']=[d for d in vm['Displays'] if d['Name'] not in ('Global plan','Local path','Local costmap')]
    save('go2.rviz',ui)
if __name__=='__main__':generate()
