"""Observe actual laser scans, wheel joints, odometry and TF during unchanged stage-4 motion."""
import json
import math
import statistics
import time
from collections import deque
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from rclpy.duration import Duration
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan, JointState
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformListener
from gazebo_sim.sensor_math import relative_pose,pose_error,ray_index
from gazebo_sim.world import STARTS,GOALS,POSITION_TOLERANCE
from gazebo_sim.test_physics import yaw,dist

LIDAR_TOL=.10
ODOM_POS_TOL=.15
ODOM_YAW_TOL=.15
TF_POS_TOL=.025
TF_YAW_TOL=.025
MAX_SYNC_NS=40_000_000
READY=Path("/tmp/swarm-sensors-ready")
DONE=Path("/tmp/swarm-sensors-done")

def stamp(msg):
    return msg.sec*10**9+msg.nanosec
def xyz(p,q):return (p.x,p.y,yaw(q))

def main():
    rclpy.init()
    node=Node("warehouse_sensor_validation")
    tf=Buffer(cache_time=Duration(seconds=30));listener=TransformListener(tf,node)
    gt=[deque(maxlen=2000),deque(maxlen=2000)]
    odom=[deque(maxlen=2000),deque(maxlen=2000)]
    scans=[[],[]];scan_counts=[0,0];joints=[{},{}]
    rows=[[],[]];origins=[];odom_origins=[];last_stamp=[-1,-1]
    def pose_cb(m,i):
        assert len(m.transforms)==1,"Expected a single ground-truth model transform"
        t=m.transforms[0]
        gt[i].append((stamp(t.header.stamp),xyz(t.transform.translation,t.transform.rotation)))
    def odom_cb(m,i):
        assert m.header.frame_id==f"robot_{i}/odom" and m.child_frame_id==f"robot_{i}/base_link"
        odom[i].append((stamp(m.header.stamp),xyz(m.pose.pose.position,m.pose.pose.orientation)))
    def scan_cb(m,i):
        assert len(m.ranges)==361 and m.angle_increment>0
        assert abs(m.range_min-.08)<.005 and abs(m.range_max-10)<.005
        assert abs(m.angle_min+math.pi)<.01 and abs(m.angle_max-math.pi)<.01
        scan_counts[i]+=1
        if not READY.exists() and len(scans[i])<10:
            front=m.ranges[ray_index(m.angle_min,m.angle_increment,len(m.ranges),0)]
            back=m.ranges[ray_index(m.angle_min,m.angle_increment,len(m.ranges),math.pi)]
            assert math.isfinite(front) and math.isfinite(back)
            scans[i].append((front,back))
    def joint_cb(m,i):
        assert len(m.name)==len(m.position)==len(m.velocity)
        for name,p,v in zip(m.name,m.position,m.velocity):
            key=name.split("::")[-1]
            if key not in ("left_joint","right_joint"):continue
            assert math.isfinite(p) and math.isfinite(v)
            rec=joints[i].setdefault(key,{"min_position":p,"max_position":p,"max_abs_velocity":0.0,"samples":0})
            rec["min_position"]=min(rec["min_position"],p);rec["max_position"]=max(rec["max_position"],p)
            rec["max_abs_velocity"]=max(rec["max_abs_velocity"],abs(v));rec["samples"]+=1
    for i in range(2):
        node.create_subscription(TFMessage,f"/model/robot_{i}/pose",lambda m,i=i:pose_cb(m,i),qos_profile_sensor_data)
        node.create_subscription(Odometry,f"/model/robot_{i}/odometry",lambda m,i=i:odom_cb(m,i),qos_profile_sensor_data)
        node.create_subscription(LaserScan,f"/model/robot_{i}/scan",lambda m,i=i:scan_cb(m,i),qos_profile_sensor_data)
        node.create_subscription(JointState,f"/model/robot_{i}/joint_state",lambda m,i=i:joint_cb(m,i),qos_profile_sensor_data)
    def spin():rclpy.spin_once(node,timeout_sec=.02)
    def collect():
        for i in range(2):
            if not gt[i] or not odom[i]:continue
            ts,o=odom[i][-1]
            if ts<=last_stamp[i] or ts<=0:continue
            gs,g=min(gt[i],key=lambda item:abs(item[0]-ts))
            if abs(gs-ts)>MAX_SYNC_NS:continue
            t=Time(nanoseconds=ts)
            if not tf.can_transform(f"robot_{i}/odom",f"robot_{i}/base_link",t):continue
            tr=tf.lookup_transform(f"robot_{i}/odom",f"robot_{i}/base_link",t).transform
            actual=relative_pose(origins[i],g);estimated=relative_pose(odom_origins[i],o)
            ep,ey=pose_error(actual,estimated)
            tp,ty=pose_error(o,xyz(tr.translation,tr.rotation))
            assert ep<=ODOM_POS_TOL and ey<=ODOM_YAW_TOL,f"Odometry error robot {i}: {ep}, {ey}; actual={actual}, estimated={estimated}, sync_ns={abs(gs-ts)}"
            assert tp<=TF_POS_TOL and ty<=TF_YAW_TOL,f"TF/odometry mismatch robot {i}: {tp}, {ty}"
            last_stamp[i]=ts
            rows[i].append({"stamp_ns":ts,"sync_delta_ns":abs(gs-ts),"ground_truth_relative":actual,
                            "odometry_relative":estimated,"odom_position_error_m":ep,"odom_yaw_error_rad":ey,
                            "tf_position_error_m":tp,"tf_yaw_error_rad":ty})
    try:
        end=time.monotonic()+55
        while time.monotonic()<end:
            spin()
            if all(len(scans[i])>=5 and len(gt[i])>=5 and len(odom[i])>=5
                   and len(joints[i])==2 and tf.can_transform(f"robot_{i}/odom",f"robot_{i}/base_link",Time()) for i in range(2)):
                break
        else:raise AssertionError(f"Missing real sensor data: scans={list(map(len,scans))}, poses={list(map(len,gt))}, odom={list(map(len,odom))}, joints={joints}")
        expected=((4.55,.5),(5.5,2.5))
        lidar=[]
        for i in range(2):
            assert dist(gt[i][-1][1],(STARTS[i][0]+.5,STARTS[i][1]+.5))<.04
            med=tuple(statistics.median(s[k] for s in scans[i]) for k in (0,1))
            assert all(abs(x-y)<=LIDAR_TOL for x,y in zip(med,expected[i])),f"LiDAR robot {i}: expected {expected[i]}, got {med}"
            lidar.append({"robot":i,"expected_m":expected[i],"measured_m":med,"samples":scans[i]})
            origins.append(gt[i][-1][1]);odom_origins.append(odom[i][-1][1])
        READY.touch()
        print("WAREHOUSE_LIDAR=PASS "+json.dumps(lidar),flush=True)
        end=time.monotonic()+240
        while time.monotonic()<end:
            spin();collect()
            if DONE.exists():break
        else:raise AssertionError("Unchanged stage-4 motion did not finish")
        end=time.monotonic()+.6
        while time.monotonic()<end:spin();collect()
        summary=[]
        for i in range(2):
            assert len(rows[i])>=100,f"Insufficient synchronized samples: {len(rows[i])}"
            assert scan_counts[i]>=20
            assert dist(gt[i][-1][1],(GOALS[i][0]+.5,GOALS[i][1]+.5))<=POSITION_TOLERANCE
            assert dist(rows[i][-1]["ground_truth_relative"],(0,0))>=2.5
            for wheel in ("left_joint","right_joint"):
                rec=joints[i][wheel]
                assert rec["samples"]>=100 and rec["max_abs_velocity"]>=1.0
                assert rec["max_position"]-rec["min_position"]>=1.0
            summary.append({"robot":i,"synchronized_samples":len(rows[i]),"lidar_messages":scan_counts[i],
                            "max_odom_position_error_m":max(r["odom_position_error_m"] for r in rows[i]),
                            "max_odom_yaw_error_rad":max(r["odom_yaw_error_rad"] for r in rows[i]),
                            "max_tf_position_error_m":max(r["tf_position_error_m"] for r in rows[i]),
                            "max_tf_yaw_error_rad":max(r["tf_yaw_error_rad"] for r in rows[i]),"wheel_joints":joints[i]})
        evidence={"lidar":lidar,"summary":summary,"trace":rows,"limits":{"lidar_m":LIDAR_TOL,"odom_m":ODOM_POS_TOL,"odom_rad":ODOM_YAW_TOL,"tf_m":TF_POS_TOL,"tf_rad":TF_YAW_TOL,"sync_ns":MAX_SYNC_NS}}
        Path("warehouse-stage5-evidence.json").write_text(json.dumps(evidence,indent=2)+"\n")
        print("WAREHOUSE_SENSORS_ODOM_TF_JOINTS=PASS "+json.dumps(summary),flush=True)
    finally:
        node.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
