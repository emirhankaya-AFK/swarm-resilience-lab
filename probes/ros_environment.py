"""Actual environment smoke test, not Swarm integration or physical validation."""
import time
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import String
from std_srvs.srv import Trigger
from rosgraph_msgs.msg import Clock

def main():
    rclpy.init()
    a=rclpy.create_node("swarm_probe_publisher")
    b=rclpy.create_node("swarm_probe_subscriber")
    executor=SingleThreadedExecutor()
    executor.add_node(a);executor.add_node(b)
    received=[];clocks=[]
    sub=b.create_subscription(String,"/swarm_probe/message",lambda m:received.append(m.data),10)
    clock_sub=b.create_subscription(Clock,"/clock",lambda m:clocks.append(m.clock.sec*1000000000+m.clock.nanosec),qos_profile_sensor_data)
    pub=a.create_publisher(String,"/swarm_probe/message",10)
    def reply(request,response):
        response.success=True;response.message="environment-probe-ok";return response
    service=a.create_service(Trigger,"/swarm_probe/check",reply)
    client=b.create_client(Trigger,"/swarm_probe/check")
    future=None
    try:
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            pub.publish(String(data="swarm-probe"))
            if future is None and client.service_is_ready():future=client.call_async(Trigger.Request())
            executor.spin_once(timeout_sec=.1)
            if received and future is not None and future.done() and len(clocks)>=2 and clocks[-1]>clocks[0]>0:break
        assert "swarm-probe" in received,"ROS publisher/subscriber failed"
        assert future is not None and future.done(),"ROS service did not respond"
        result=future.result()
        assert result.success and result.message=="environment-probe-ok","ROS service returned invalid data"
        assert len(clocks)>=2 and clocks[-1]>clocks[0]>0,"Gazebo clock did not advance through ROS bridge"
        print("ROS_JAZZY_PUBSUB=PASS")
        print("ROS_JAZZY_SERVICE=PASS")
        print(f"GAZEBO_BRIDGED_CLOCK=PASS first_ns={clocks[0]} last_ns={clocks[-1]} messages={len(clocks)}")
    finally:
        executor.shutdown()
        a.destroy_node();b.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
