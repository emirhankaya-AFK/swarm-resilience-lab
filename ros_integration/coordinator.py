"""Run the verified discrete mission model via ROS 2, without commanding hardware."""
import json
import re
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from geometry_msgs.msg import PoseStamped, TransformStamped
from nav_msgs.msg import Path
from std_msgs.msg import String
from std_srvs.srv import Trigger
from tf2_ros import StaticTransformBroadcaster
from planner import Grid
from simulation import simulate, verify
from scale_v2 import deadline_call

MAX_ROBOTS = 8
FRAME = "swarm_grid"

def integer(value, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError("Integer outside allowed range")
    return value

def decode(payload):
    if len(payload.encode("utf-8")) > 64000:
        raise ValueError("Scenario exceeds 64 kB")
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError("Scenario must be an object")
    request_id = data.get("request_id")
    if not isinstance(request_id,str) or re.fullmatch(r"[A-Za-z0-9_-]{1,64}",request_id) is None:
        raise ValueError("Invalid request_id")
    w,h = integer(data["width"],1,32),integer(data["height"],1,32)
    def cells(seq, maximum):
        if not isinstance(seq,list) or len(seq)>maximum:
            raise ValueError("Invalid cell list")
        result=[]
        for cell in seq:
            if not isinstance(cell,list) or len(cell)!=2:
                raise ValueError("Invalid cell")
            result.append((integer(cell[0],0,w-1),integer(cell[1],0,h-1)))
        if len(set(result))!=len(result):
            raise ValueError("Duplicate cell")
        return result
    grid=Grid(w,h,frozenset(cells(data.get("walls",[]),w*h)))
    starts,tasks=cells(data["starts"],MAX_ROBOTS),cells(data["tasks"],MAX_ROBOTS)
    if not 1<=len(starts)==len(tasks) or any(not grid.free(p) for p in starts+tasks):
        raise ValueError("Invalid robot endpoints")
    energy=data["energy"]
    if not isinstance(energy,list) or len(energy)!=len(starts):
        raise ValueError("Invalid energy list")
    energy=[integer(e,10,1000000) for e in energy]
    horizon=integer(data.get("horizon",50),1,100)
    policy=data.get("policy","cbs")
    if policy not in ("cbs","priority","stop"):
        raise ValueError("Invalid policy")
    fault=data.get("fault")
    if fault is not None:
        if not isinstance(fault,list) or len(fault)!=2:
            raise ValueError("Invalid fault")
        fault=(integer(fault[0],0,len(starts)-1),integer(fault[1],0,horizon))
    return request_id,grid,starts,tasks,energy,policy,fault,horizon

class Coordinator(Node):
    def __init__(self):
        super().__init__("swarm_coordinator")
        qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL,reliability=ReliabilityPolicy.RELIABLE)
        self.status=self.create_publisher(String,"/swarm/status",qos)
        self.results=self.create_publisher(String,"/swarm/result",qos)
        self.paths=[self.create_publisher(Path,f"/swarm/robot_{i}/path",qos) for i in range(MAX_ROBOTS)]
        self.sub=self.create_subscription(String,"/swarm/scenario",self.receive,10)
        self.service=self.create_service(Trigger,"/swarm/run",self.run_mission)
        self.broadcaster=StaticTransformBroadcaster(self)
        transform=TransformStamped()
        transform.header.stamp=self.get_clock().now().to_msg()
        transform.header.frame_id="map";transform.child_frame_id=FRAME
        transform.transform.rotation.w=1.0
        self.broadcaster.sendTransform(transform)
        self.pending=None
        self.publish_status("idle",None)

    def publish_status(self,state,request_id,**extra):
        self.status.publish(String(data=json.dumps({"state":state,"request_id":request_id,**extra})))

    def clear_results(self):
        stamp=self.get_clock().now().to_msg()
        self.results.publish(String(data=json.dumps({"request_id":None,"report":None})))
        for pub in self.paths:
            msg=Path();msg.header.frame_id=FRAME;msg.header.stamp=stamp;pub.publish(msg)

    def receive(self,msg):
        self.pending=None
        self.clear_results()
        try:
            self.pending=decode(msg.data)
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError) as exc:
            self.publish_status("rejected",None,error=str(exc)[:160]);return
        self.publish_status("ready",self.pending[0])

    def run_mission(self,request,response):
        if self.pending is None:
            response.success=False;response.message="No valid scenario";return response
        request_id,grid,starts,tasks,energy,policy,fault,horizon=self.pending
        self.pending=None  # one execution per accepted message
        self.publish_status("running",request_id)
        try:
            result,_,timed_out=deadline_call(lambda:simulate(grid,starts,tasks,energy,policy=policy,fault=fault,horizon=horizon,node_limit=300),2.0)
            if timed_out:
                response.success=False;response.message="Planning deadline exceeded"
                self.publish_status("timeout",request_id);return response
            verify(grid,result,tasks)
            stamp=self.get_clock().now().to_msg()
            for i,pub in enumerate(self.paths):
                path=Path();path.header.frame_id=FRAME;path.header.stamp=stamp
                if i<len(starts):
                    for frame in result["trace"]:
                        x,y=frame["positions"][i]
                        pose=PoseStamped();pose.header=path.header
                        pose.pose.position.x=x+0.5;pose.pose.position.y=y+0.5
                        pose.pose.orientation.w=1.0
                        path.poses.append(pose)
                pub.publish(path)
            self.results.publish(String(data=json.dumps({"request_id":request_id,"report":result})))
            self.publish_status("finished",request_id,outcome=result["status"])
            response.success=True;response.message=request_id
        except Exception as exc:
            self.clear_results()
            self.publish_status("error",request_id,error=str(exc)[:160])
            response.success=False;response.message="Mission verification failed"
        return response

def main():
    rclpy.init()
    node=Coordinator()
    try:rclpy.spin(node)
    finally:
        node.destroy_node()
        if rclpy.ok():rclpy.shutdown()

if __name__=="__main__":main()
