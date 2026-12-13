# Stage 5 — instrumented virtual robot

This adds simulated 2D LiDAR, wheel joint state and wheel-encoder odometry/TF on both of the stage-4 robots. It does not claim a hardware-calibrated model. The stage-4 motion and clearance test is run unchanged on the instrumented world. Sensor observations come from actual Gazebo systems through ROS, not from a synthetic ray calculation or copied ground truth.

## Frozen before first run

- Chassis mass 3 kg, radius 0.20 m, height 0.10 m. Two 0.25 kg wheels of radius 0.08 m and separation 0.34 m; 0.10 kg caster of radius 0.035 m. Inertia tensors are specified in SDF. Circular collision envelope remains 0.25 m.
- Simulated GPU LiDAR at (0,0,0.12) m in chassis frame; 361 samples over ±π, 10 Hz, range 0.08–10 m, 0.01 m resolution and Gaussian range noise σ=0.01 m. Headless OGRE2/EGL software rendering; no paid GPU.
- Initial expected front/back ranges: robot 0: 4.55/0.50 m (shelf/wall); robot 1: 5.50/2.50 m (walls). Median of at least five scans must be within 0.10 m for every reference ray; both robots must produce at least 20 scans.
- Odometry: actual DiffDrive wheel-based output, 50 Hz. Compare origin-relative planar pose to independently published model pose with timestamp difference <=40 ms; all compared samples must satisfy position error <=0.15 m and yaw error <=0.15 rad. At least 100 synchronized samples per robot; end displacement >=2.5 m.
- TF: actual bridged robot_i/odom -> robot_i/base_link; lookup at odometry timestamp must agree within 0.025 m and 0.025 rad.
- Both wheels must publish at least 100 joint samples with position range >=1 rad and peak absolute angular velocity >=1 rad/s.
- All stage-4 position and clearance assertions remain unchanged. No pass is inferred from package installation or a missing sensor stream.

Run the workflow or generate the instrumented world with `python3 -m gazebo_sim.world --sensors --output warehouse.sdf`, then `gz sim -s -r --headless-rendering warehouse.sdf`. See the workflow for bridge mappings and concurrent observer/motion commands. The artifact stores the SDF, original stage-4 motion evidence, timestamped odometry/ground-truth/TF comparisons, wheel joint observations and measured LiDAR reference ranges.

Inspected references:
- https://gazebosim.org/docs/harmonic/sensors/ — Sensors plugin and GPU LiDAR SDF.
- https://gazebosim.org/api/sim/8/headless_rendering.html — EGL and software rendering support.
- https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1JointStatePublisher.html — joint state output.
- https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1DiffDrive.html — wheel-odometry and TF topics.

## First-run regression and model correction

[Run 49171160874](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49171160874) passed stage-4 motion (minimum separation 0.204 m) and all four initial LiDAR reference checks but failed odometry at 0.150277 m and 0.139863 rad for robot 1. The acceptance tolerance is unchanged. The cylinder collision tread can create multiple or offset contact points during differential turns. For the instrumented model only, use a rounded spherical contact approximation at the same axle, preserving wheel radius, inertia, cylinder visual and the 0.25 m envelope. This is a model correction hypothesis, not a validated conclusion until the identical tests pass. The original stage-4 plain model and prior evidence are unchanged. Diagnostic failures now print both measured and estimated poses.
