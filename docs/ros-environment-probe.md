# Stage 3 entry gate: ROS/Gazebo runtime probe

This isolated check uses the existing standard Ubuntu 24.04 GitHub Actions runner, not a new VPS, physical robot, or paid service. It installs the official ROS Jazzy base and ROS/Gazebo packages, checks Gazebo Sim major version 8 (Harmonic), starts a headless SDF world, and requires real ROS message exchange, a service round trip and increasing simulated time delivered through the ROS/Gazebo bridge. This is an environment capability test only; no fleet ROS integration or physics model is certified.

Inspected installation/runtime documentation:
- ROS Jazzy Ubuntu package guide: https://repo.test.ros2.org/en/jazzy/Installation/Ubuntu-Install-Debs.html (official documentation mirror; apt source and ROS base installation).
- Gazebo Harmonic ROS installation: https://gazebosim.org/docs/harmonic/ros_installation/ (Jazzy/Harmonic pairing and vendor packages).
- Gazebo Harmonic getting started: https://gazebosim.org/docs/harmonic/getstarted/ (headless server mode).
- ros_gz_bridge Jazzy README: https://github.com/gazebosim/ros_gz/blob/jazzy/ros_gz_bridge/README.md (clock bridge mapping).

Only successful runtime evidence permits entry into stage 3. If installation, middleware or clock checks fail, preserve the exact failure. Do not replace the accepted environment or quality criteria without user approval. This probe does not test the user's local computer.
