"""Real Gazebo movement with a ROS-connected simulated fault interlock."""
import json,time,math
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool,Empty
from sensor_msgs.msg import LaserScan,JointState
from tf2_msgs.msg import TFMessage
from rosgraph_msgs.msg import Clock
from fault_supervisor import Supervisor
from gazebo_sim.clearance import require_clearance
from gazebo_sim.test_physics import dist,yaw

def main():
    rclpy.init();n=Node("warehouse_fault_validation");s=Supervisor()
    poses={};clock=[0];wheel={};inject={"sensor":False,"communication":False,"motor":False}
    desired=[0.];last=[0.];rows=[];min_clearance=[float("inf")]
    def pose(m,i):
        assert len(m.transforms)==1
        t=m.transforms[0].transform;p=t.translation
        poses[i]=(p.x,p.y,yaw(t.rotation),time.monotonic())
    def scan(m):
        if not inject["sensor"] and len(m.ranges)==361:s.sensor(time.monotonic())
    def joints(m):
        for name,v in zip(m.name,m.velocity):
            k=name.split("::")[-1]
            if k in ("left_joint","right_joint"):wheel[k]=(v,time.monotonic())
    for i in range(2):
        n.create_subscription(TFMessage,f"/model/robot_{i}/pose",lambda m,i=i:pose(m,i),qos_profile_sensor_data)
    n.create_subscription(Clock,"/clock",lambda m:clock.__setitem__(0,m.clock.sec*10**9+m.clock.nanosec),qos_profile_sensor_data)
    n.create_subscription(LaserScan,"/model/robot_0/scan",scan,qos_profile_sensor_data)
    n.create_subscription(JointState,"/model/robot_0/joint_state",joints,qos_profile_sensor_data)
    n.create_subscription(Empty,"/swarm/fault_test/heartbeat",lambda m:s.heartbeat(time.monotonic()),10)
    n.create_subscription(Bool,"/swarm/fault_test/motor_health",lambda m:s.motor(m.data),10)
    hp=n.create_publisher(Empty,"/swarm/fault_test/heartbeat",10)
    mp=n.create_publisher(Bool,"/swarm/fault_test/motor_health",10)
    pub=n.create_publisher(Twist,"/model/robot_0/cmd_vel",10)
    def send(v,w):
        m=Twist();m.linear.x=float(v);m.angular.z=float(w);pub.publish(m)
    def step():
        rclpy.spin_once(n,timeout_sec=.01);now=time.monotonic()
        if now-last[0]>=.025:
            last[0]=now
            if not inject["communication"]:hp.publish(Empty())
            mp.publish(Bool(data=not inject["motor"]))
            v,w=s.command(now,desired[0],0.);send(v,w)
            if len(poses)==2:
                assert all(now-p[3]<.5 for p in poses.values()),"Ground truth stale"
                clearance=min(require_clearance([poses[i][:3] for i in range(2)]).values())
                min_clearance[0]=min(min_clearance[0],clearance)
                rows.append({"wall_s":now,"sim_ns":clock[0],"pose":list(poses[0][:3]),"output":v,"latched":s.latched,"reason":s.reason,"clearance_m":clearance})
    def until(fn,seconds=10):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            step()
            if fn():return
        raise AssertionError("Deadline exceeded: "+str({"faults":s.faults(time.monotonic()),"pose":poses,"wheel":wheel}))
    def interval(seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:step()
    def healthy():return not s.faults(time.monotonic())
    def still():
        now=time.monotonic()
        return len(wheel)==2 and all(abs(v)<.3 and now-t<.5 for v,t in wheel.values())
    reports=[]
    try:
        until(lambda:len(poses)==2 and len(wheel)==2 and clock[0]>0 and pub.get_subscription_count()>0 and healthy(),25)
        interval(.4);assert s.reset(time.monotonic())
        for fault in ("motor","sensor","communication"):
            desired[0]=-.20
            start=poses[0][:3];until(lambda:dist(start,poses[0])>=.08)
            origin=poses[0][:3];ts=time.monotonic();inject[fault]=True
            until(lambda:s.latched,1.0)
            latency=time.monotonic()-ts
            assert s.reason==fault,(fault,s.reason)
            assert latency<=.55,(fault,latency)
            assert not s.reset(time.monotonic())
            interval(.6);until(still,3)
            stopped=poses[0][:3];drift=dist(origin,stopped)
            assert drift<=.15,(fault,drift)
            inject[fault]=False;until(healthy,5)
            interval(.6)
            assert s.latched and still() and dist(stopped,poses[0])<=.025
            assert s.reset(time.monotonic())
            until(lambda:dist(stopped,poses[0])>=.08)
            desired[0]=0.;interval(.5);until(still,3)
            reports.append({"fault":fault,"detection_s":latency,"stop_distance_m":drift,"recovered":True})
            print("WAREHOUSE_FAULT=PASS "+json.dumps(reports[-1]),flush=True)
        assert len(rows)>=100 and min_clearance[0]>=.10
        Path("warehouse-fault-evidence.json").write_text(json.dumps({"reports":reports,"minimum_clearance_m":min_clearance[0],"trace":rows},indent=2)+"\n")
    finally:
        desired[0]=0.
        for _ in range(10):send(0.,0.);rclpy.spin_once(n,timeout_sec=.02)
        n.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
