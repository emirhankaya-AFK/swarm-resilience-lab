# Stage 4 — physical warehouse simulation (simulation only)

A generated 8 × 6 metre warehouse with six shelf obstacles, outer walls, two independently driven robots, inertial links, wheel joints and a caster. The matching planner grid uses one-metre cells. The world and geometry validator share the same explicit map. Gazebo executes wheel dynamics and the ROS bridge transports velocity commands and model ground-truth poses; the integration test does not teleport robots. The static environment needs no online assets.

Pre-test acceptance: both robots must physically travel at least 2.5 m, robot 1 must turn at least 1 radian, every discrete waypoint must settle within 0.065 m, final target error <= 0.065 m, at least 100 timestamped samples, advancing simulation clock, no clearance below 0.10 m at any observed sample. A 0.25 m circular envelope conservatively includes chassis, wheels and caster; clearance checks cover robot-robot, robot-shelf and robot-wall separation. The independent checker must reject deliberately overlapping robot, wall and shelf test fixtures. This is a sampled geometric clearance test, not a proof of continuous-time safety or a physical contact-sensor test. The conservative envelope and clearance threshold are fixed before the first CI run.

The test uses actual model poses (not wheel odometry) as feedback. Controller limits are 0.36 m/s and 1.25 rad/s; proportional gains are 1.15 and 2.2. Physics runs at 1 ms. Model pose and wheel odometry are published at 50 Hz. Sensor/odometry validation and more realistic robot model are stage 5; hardware is out of scope.

Run after installing the same verified ROS Jazzy/Gazebo Harmonic packages as stage 3:

```sh
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=71 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST GZ_PARTITION=swarm-warehouse
python3 -m gazebo_sim.world --output warehouse.sdf
gz sim -s -r warehouse.sdf
```

In another terminal with the same environment, start the command/pose/clock bridge (see CI command), then run `python3 -m gazebo_sim.test_physics`. The simulator can also run with a GUI by omitting `-s` on a suitable local system.

Inspected technical references:
- https://gazebosim.org/docs/harmonic/building_robot/ — SDF model, differential wheels and ball-joint caster.
- https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1DiffDrive.html — joint, velocity and odometry plugin configuration.
- https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1PosePublisher.html — model pose vectors and update frequency.
- https://index.ros.org/p/ros_gz_bridge/ — ROS/Gazebo bridge message mappings.

The result artifact retains measured poses, time, clearance and actual final errors. No physical digital twin claim is made.
