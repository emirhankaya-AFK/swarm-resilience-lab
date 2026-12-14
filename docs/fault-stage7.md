# Stage 7 — fault injection and latched command interlock

The simulation-only supervisor starts inhibited. Motor-health false, stale LiDAR delivery or stale command heartbeat inhibits velocity output. Freshness is measured using a monotonic clock, with a 350 ms deadline. Output remains inhibited until all inputs are healthy and an explicit reset is accepted. Command limits remain 0.36 m/s and 1.25 rad/s. Invalid numeric commands also latch the interlock. This is not a safety-certified controller.

The Gazebo test runs after the unchanged stage-4/5 movement and sensor checks and stage-6 telemetry calculation. A real ROS velocity publisher drives robot 0 backwards in the simulated warehouse. Motor-health false represents a reported drive-disable fault, not physical motor breakage; LiDAR delivery is deliberately suppressed before the supervisor; heartbeat publishing is interrupted while the local ROS-to-Gazebo command path remains available. Thus this verifies local safe-stop and recovery under these injected faults, not loss of the entire actuator network or hardware safety.

Frozen acceptance: each fault must occur while the robot moves at least 0.08 m, latch within 0.55 s, refuse reset while unhealthy, stop within 0.15 m from the injection point, show both wheels below 0.3 rad/s after settling, remain stopped after input restoration until explicit reset (drift <=0.025 m), then resume movement at least 0.08 m. Preserve 0.10 m minimum sampled clearance throughout. At least 100 trace samples; all three fault types required. Unit tests cover startup, simultaneous faults, stale/future input, invalid commands, recovery and limits.

The previous CBS/priority mission recovery continues to use stopped robots as obstacles. This supervisor is a separate virtual-robot interlock, not automatic physical fleet replanning. Run the stage-7 workflow for actual ROS/Gazebo evidence.

```mermaid
stateDiagram-v2
  [*] --> Inhibited
  Inhibited --> Enabled: fresh inputs and explicit reset
  Enabled --> Inhibited: unhealthy input or invalid command
  Inhibited --> Inhibited: input restored without reset
```
