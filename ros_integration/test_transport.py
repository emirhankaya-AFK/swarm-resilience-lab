"""Cross-process ROS interface integration; coordinator and Gazebo must be running."""
import json
import time
from pathlib import Path as FilePath
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from nav_msgs.msg import Path
from std_msgs.msg import String
from std_srvs.srv import Trigger
from rosgraph_msgs.msg import Clock
from tf2_ros import Buffer, TransformListener
from planner import Grid
from simulation import verify

def main():
    rclpy.init()
    n=Node("swarm_transport_integration")
    qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL,reliability=ReliabilityPolicy.RELIABLE)
    statuses=[];results=[];paths={};clocks=[]
    n.create_subscription(String,"/swarm/status",lambda m:statuses.append(json.loads(m.data)),qos)
    n.create_subscription(String,"/swarm/result",lambda m:results.append(json.loads(m.data)),qos)
    for i in range(8):
        n.create_subscription(Path,f"/swarm/robot_{i}/path",lambda m,i=i:paths.update({i:m}),qos)
    n.create_subscription(Clock,"/clock",lambda m:clocks.append(m.clock.sec*10**9+m.clock.nanosec),qos_profile_sensor_data)
    pub=n.create_publisher(String,"/swarm/scenario",10)
    client=n.create_client(Trigger,"/swarm/run")
    tf=Buffer();listener=TransformListener(tf,n)
    def until(predicate,seconds=15):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            rclpy.spin_once(n,timeout_sec=.05)
            if predicate():return
        raise AssertionError("Timed out waiting for integration evidence")
    def send(data,expected,request_id):
        pub.publish(String(data=json.dumps(data)))
        until(lambda:statuses and statuses[-1]["state"]==expected and statuses[-1]["request_id"]==request_id)
    def call():
        future=client.call_async(Trigger.Request());until(future.done);return future.result()
    records=[]
    try:
        until(lambda:pub.get_subscription_count()>0 and client.service_is_ready() and len(clocks)>1 and clocks[-1]>clocks[0]>0)
        until(lambda:tf.can_transform("map","swarm_grid",Time()))
        transform=tf.lookup_transform("map","swarm_grid",Time())
        assert transform.child_frame_id=="swarm_grid" and transform.transform.rotation.w==1.0
        print("SWARM_TF_LOOKUP=PASS",flush=True)
        assert not call().success
        case={"width":5,"height":3,"walls":[],"starts":[[0,0],[0,2]],"tasks":[[4,2],[4,0]],"energy":[180,180],"fault":[0,1]}
        for policy in ("cbs","priority","stop"):
            rid="integration-"+policy
            data={**case,"policy":policy,"request_id":rid}
            send(data,"ready",rid)
            response=call()
            assert response.success and response.message==rid
            until(lambda:results and results[-1]["request_id"]==rid and statuses[-1]["state"]=="finished")
            report=results[-1]["report"]
            # ROS JSON uses lists; normalize cells for the independent verifier.
            for frame in report["trace"]:frame["positions"]=[tuple(p) for p in frame["positions"]]
            verify(Grid(5,3),report,[tuple(p) for p in case["tasks"]])
            assert report["completed"]==(0 if policy=="stop" else 2)
            until(lambda:all(i in paths and len(paths[i].poses)==len(report["trace"]) for i in range(2)))
            for i in range(2):
                assert paths[i].header.frame_id=="swarm_grid"
                for pose,frame in zip(paths[i].poses,report["trace"]):
                    x,y=frame["positions"][i]
                    assert pose.header.frame_id=="swarm_grid"
                    assert (pose.pose.position.x,pose.pose.position.y)==(x+.5,y+.5)
            assert not call().success
            records.append({"policy":policy,"report":report,"path_lengths":[len(paths[i].poses) for i in range(2)]})
            print("SWARM_ROS_POLICY=PASS "+policy,flush=True)
        send({**case,"request_id":"valid-pending"},"ready","valid-pending")
        send({"request_id":"bad","width":999},"rejected",None)
        assert not call().success
        until(lambda:all(i in paths and not paths[i].poses for i in range(8)) and results[-1]["report"] is None)
        assert clocks[-1]>clocks[0]
        evidence={"policies":records,"tf":{"parent":"map","child":"swarm_grid"},"clock":{"first_ns":clocks[0],"last_ns":clocks[-1]},"invalid_input_rejected":True}
        FilePath("ros-stage3-evidence.json").write_text(json.dumps(evidence,indent=2)+"\n")
        print("SWARM_ROS_SERVICE_PATHS_CLOCK_INVALID=PASS",flush=True)
    finally:
        n.destroy_node()
        rclpy.shutdown()
if __name__=="__main__":main()
