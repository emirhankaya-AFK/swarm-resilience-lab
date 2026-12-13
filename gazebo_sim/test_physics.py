"""Actual Gazebo pose feedback + ROS velocity commands, no pose teleportation."""
import json
import math
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Twist
from rosgraph_msgs.msg import Clock
from tf2_msgs.msg import TFMessage
from planner import cbs,at
from audit_v2 import path_valid
from gazebo_sim.world import grid,STARTS,GOALS,POSITION_TOLERANCE,MIN_CLEARANCE
from gazebo_sim.clearance import require_clearance

def wrap(a):return math.atan2(math.sin(a),math.cos(a))
def yaw(q):return math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
def dist(p,q):return math.hypot(p[0]-q[0],p[1]-q[1])
def clip(v,lo,hi):return min(hi,max(lo,v))

def main():
    rclpy.init()
    node=Node("warehouse_physics_integration")
    clock=[0];observed={};samples=[];minima={"robot":1e9,"wall":1e9,"shelf":1e9}
    node.create_subscription(Clock,"/clock",lambda m:clock.__setitem__(0,m.clock.sec*10**9+m.clock.nanosec),qos_profile_sensor_data)
    def receive(msg,i):
        if len(msg.transforms)!=1:
            raise AssertionError(f"Expected one model ground-truth transform, received {len(msg.transforms)}")
        t=msg.transforms[0].transform;p=t.translation
        observed[i]=(p.x,p.y,yaw(t.rotation),p.z,time.monotonic())
    pubs=[]
    for i in range(2):
        node.create_subscription(TFMessage,f"/model/robot_{i}/pose",lambda m,i=i:receive(m,i),qos_profile_sensor_data)
        pubs.append(node.create_publisher(Twist,f"/model/robot_{i}/cmd_vel",10))
    def send(i,v=0.,w=0.):
        cmd=Twist();cmd.linear.x=float(v);cmd.angular.z=float(w);pubs[i].publish(cmd)
    def stop():
        for i in range(2):send(i)
    def spin():rclpy.spin_once(node,timeout_sec=.02)
    def sample():
        p=[observed[i] for i in range(2)]
        assert all(time.monotonic()-x[4]<.5 for x in p),"Ground truth stopped updating"
        assert all(.07<x[3]<.25 for x in p),"Unexpected vertical model motion"
        d=require_clearance([x[:3] for x in p])
        for k,v in d.items():minima[k]=min(minima[k],v)
        if not samples or clock[0]-samples[-1]["sim_ns"]>=20_000_000:
            samples.append({"sim_ns":clock[0],"poses":[list(x[:4]) for x in p],"clearance_m":d})
    def advance(targets,phase):
        start=time.monotonic();last=0
        while time.monotonic()-start<35:
            spin()
            if len(observed)!=2:continue
            sample()
            if time.monotonic()-last<.035:continue
            last=time.monotonic();done=True
            for i,q in enumerate(targets):
                p=observed[i];remaining=dist(p,q)
                if remaining<=POSITION_TOLERANCE*.65:
                    send(i);continue
                done=False
                heading=wrap(math.atan2(q[1]-p[1],q[0]-p[0])-p[2])
                angular=clip(2.2*heading,-1.25,1.25)
                linear=0 if abs(heading)>.12 else min(.36,1.15*remaining)*max(0,math.cos(heading))
                send(i,linear,angular)
            if done:
                stop()
                until=time.monotonic()+.35
                while time.monotonic()<until:spin();sample()
                assert all(dist(observed[i],q)<=POSITION_TOLERANCE for i,q in enumerate(targets)),f"Waypoint tolerance failed at {phase}"
                return
        raise AssertionError(f"Waypoint deadline exceeded at {phase}: {observed}")
    try:
        end=time.monotonic()+25
        while time.monotonic()<end:
            spin()
            if len(observed)==2 and clock[0]>0 and all(p.get_subscription_count()>0 for p in pubs):break
        else:raise AssertionError("ROS/Gazebo pose, clock or command bridge unavailable")
        initial_clock=clock[0]
        initial=[list(observed[i][:4]) for i in range(2)]
        assert all(dist(initial[i],(s[0]+.5,s[1]+.5))<.04 for i,s in enumerate(STARTS)),f"Unexpected spawn positions {initial}"
        sample()
        plan=cbs(grid(),STARTS,GOALS,horizon=20,node_limit=2000)
        assert plan.status=="solved" and path_valid(grid(),STARTS,GOALS,plan.paths,20)
        print("WAREHOUSE_CBS_PLAN=PASS",flush=True)
        for tick in range(1,plan.makespan+1):
            targets=[(at(p,tick)[0]+.5,at(p,tick)[1]+.5) for p in plan.paths]
            advance(targets,tick)
            print(f"WAREHOUSE_WAYPOINT={tick}/{plan.makespan} PASS",flush=True)
        final=[list(observed[i][:4]) for i in range(2)]
        errors=[dist(final[i],(q[0]+.5,q[1]+.5)) for i,q in enumerate(GOALS)]
        assert all(e<=POSITION_TOLERANCE for e in errors),errors
        assert all(dist(initial[i],final[i])>=2.5 for i in range(2)),"Both robots must physically move"
        assert abs(wrap(final[1][2]-initial[1][2]))>=1.0,"Second robot must physically turn"
        assert len(samples)>=100 and clock[0]>initial_clock
        assert min(minima.values())>=MIN_CLEARANCE
        evidence={"initial":initial,"final":final,"goal_errors_m":errors,"min_clearance_m":minima,
                  "pose_samples":len(samples),"sim_duration_s":(clock[0]-initial_clock)/1e9,
                  "grid_paths":plan.paths,"trace":samples,
                  "position_tolerance_m":POSITION_TOLERANCE,"required_clearance_m":MIN_CLEARANCE}
        Path("warehouse-stage4-evidence.json").write_text(json.dumps(evidence,indent=2)+"\n")
        print("WAREHOUSE_PHYSICS=PASS "+json.dumps({k:v for k,v in evidence.items() if k!="trace"}),flush=True)
    finally:
        stop()
        for _ in range(5):spin()
        node.destroy_node()
        rclpy.shutdown()
if __name__=="__main__":main()
