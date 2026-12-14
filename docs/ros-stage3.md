# Stage 3: ROS 2 simulation interface

The environment gate passed on [run 49168226694](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49168226694): Jazzy pub/sub, service response, Gazebo Harmonic 8.15.0 and advancing bridged clock. This stage connects the existing discrete mission coordinator to ROS 2. No physical commands, physics fidelity or hardware validation are implied.

Use Ubuntu 24.04 with official ROS Jazzy base and ros-jazzy-ros-gz-sim/bridge. From the repository root:

```sh
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=71 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 -m ros_integration.coordinator
```

In another shell with the same ROS environment:
```sh
ros2 topic pub --once /swarm/scenario std_msgs/msg/String "{data: '{\"request_id\":\"example\",\"width\":5,\"height\":3,\"starts\":[[0,0],[0,2]],\"tasks\":[[4,2],[4,0]],\"energy\":[180,180],\"fault\":[0,1],\"policy\":\"cbs\"}'}"
ros2 topic echo /swarm/status --qos-durability transient_local --once
# Wait for ready with the matching request_id, then:
ros2 service call /swarm/run std_srvs/srv/Trigger '{}'
ros2 topic echo /swarm/result --qos-durability transient_local --once
```

Interface: /swarm/scenario (std_msgs/String JSON, reliable), /swarm/run (std_srvs/Trigger, consumes the latest validated scenario once), /swarm/status and /swarm/result (std_msgs/String JSON, transient-local), /swarm/robot_0/path through /swarm/robot_7/path (nav_msgs/Path, transient-local). Service success means a verified report was published, not necessarily mission success. Invalid scenarios clear the pending scenario and old outputs. Inputs are bounded and the planning call has a two-second Linux deadline. One caller at a time is supported. The TF tree is map -> swarm_grid, identity; cell centers are (x+0.5, y+0.5) in nominal one-metre grid coordinates. Path positions replay simulated ticks, not physical trajectories or time-parameterized commands. The clock is verified separately from mission ticks; physics coupling is reserved for later stages.

CI launches the node as a separate process, starts the headless probe world and clock bridge, then sends real scenarios and service calls, checks result traces and paths, rejects invalid inputs, and verifies TF lookup. The JSON evidence is retained as a workflow artifact.

Reference documentation:
- https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Writing-A-Simple-Py-Publisher-And-Subscriber.html
- https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Tf2/Writing-A-Tf2-Static-Broadcaster-Py.html

The first stage-3 CI attempt (49168715215) stopped before runtime validation: the unauthenticated GitHub releases/latest endpoint returned HTTP 403. The installer now pins ros2-apt-source 1.3.0, the version actually installed by the successful environment probe; no runtime assertion was removed or relaxed.

## Tested TF frame forests

```mermaid
flowchart TD
  map --> swarm_grid
  odom0[robot_0/odom] --> base0[robot_0/base_link]
  odom1[robot_1/odom] --> base1[robot_1/base_link]
```

The coordinator and physical simulation are separate test processes. No unverified map-to-odom localization transform is asserted. Stage 3 verifies the first edge; stage 5 verifies the two odometry transforms at measurement timestamps.
