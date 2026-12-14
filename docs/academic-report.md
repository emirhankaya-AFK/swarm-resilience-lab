# Fault-tolerant coordination of autonomous warehouse mobile robots

**Swarm Resilience Lab V2 — simulation-based undergraduate engineering project**

## Abstract

This work evaluates bounded conflict-based search (CBS) and fixed-priority space-time planning for multi-robot missions, with explicit fault recovery and resource constraints. A Python research core, ROS 2 Jazzy interface, Gazebo Harmonic virtual warehouse and offline browser implementation are connected through reproducible experiments. The research contribution is the integrated comparison and failure diagnosis, not invention of CBS or hardware validation. In the frozen 180-case fixed-goal benchmark, CBS solved 87 cases and fixed priority solved 132 under specified limits. CBS reduced arrival cost by 2.75 steps on their 87 jointly solved cases. Mission completion was similar, while recovery outperformed stopping all robots. Virtual robot experiments independently tested sampled clearance, sensor/odometry consistency, energy accounting and three simulated fault types.

## 1. Problem and research questions

Warehouse robots share space, have finite energy and can become unavailable. A stopped robot occupies space and its task may need reassignment. RQ1: How do the two planners trade off coverage, cost and runtime under equal wall deadlines? RQ2: Does a recovery policy preserve mission completion under matched faults? RQ3: Can the discrete design be exercised through real ROS transport and a physics simulation without claiming physical calibration?

## 2. Related work and terminology

CBS searches a conflict tree at the high level and constrained single-agent paths below it [1]. Silver's decoupled cooperative planning searches space-time [2]; our baseline is a fixed order, not its more advanced hierarchical/windowed variants. Stern et al. distinguish conflict types, stay-at-target behavior, and objective functions [3]. We forbid vertex and swapping conflicts, use four-neighbor moves and waits, and retain goal occupancy. Their benchmark sources motivate our separately bounded external subset [4]. Gazebo Harmonic provides differential-drive and sensor mechanisms used for the virtual platform [5,6]. Full texts were not available for every paper; the source ledger explicitly records inspected sections and abstracts.

The ROBOTIS multi-robot example [7] separates robots by namespaces and unique TF frame IDs. Our Harmonic test uses explicit per-robot topic names and separate frame IDs rather than the TurtleBot3 Humble launch stack.

| Existing work | Project-specific implementation |
|---|---|
| CBS [1] | Bounded paired comparison and independently checked route cost |
| Decoupled planning [2] | Fixed-order reservation baseline, not a new planning algorithm |
| MAPF benchmark [3,4] | Fixed subset plus synthetic energy/fault strata |
| Gazebo / TurtleBot3 [5–7] | Original two-robot SDF, pose-feedback tests and injected local command interlock |

## 3. System architecture and methods

```mermaid
flowchart TD
  A[Scenario / task allocation] --> B[Space-time A* / CBS / priority]
  B --> C[Discrete mission and independent verifier]
  C --> D[ROS 2 scenario, result, Path and Trigger]
  B --> E[Separate fixed-goal Gazebo integration test and pose feedback]
  E --> F[LiDAR, odometry, TF, joint telemetry]
  F --> G[Energy estimator and fault interlock]
  C --> H[JSON evidence and benchmark statistics]
  I[Browser editor] --> J[Web Worker planner]
  J --> H
```

The ROS coordinator publishes discrete mission paths; the Gazebo movement test separately executes a fixed-goal CBS plan via velocity commands and observes simulator poses. The browser implements the discrete model, not the physics engine. These are verified interfaces and test pipelines, not a single real-time physically calibrated digital twin.

Define a grid graph G=(V,E), state (v,t), Manhattan heuristic h=|x-xg|+|y-yg|, and f=g+h. A vertex conflict is simultaneous occupancy; a swap exchanges two positions in one tick. CBS branches on one constraint per conflicting agent. Sum of costs is Σ(|path_i|-1); makespan is max(|path_i|-1). Fixed priority plans sequentially with space-time reservations and can fail even when a solution exists. Both planners have finite search horizons; CBS additionally has a node cap.

Allocation minimizes summed graph distances using exact bitmask matching with energy lower bounds. After a stop, surviving agents replan with the stopped cell blocked; failed-task transfer is sequential, treating other robots as static obstacles. Original energy is abstract (move 10, wait 1, reserve 10). Stage 6 separately models joules: E_move=5 W×4 s+40 J/m×1 m=60 J; E_charge=min(capacity-E,20 W×Δt); capacity 1200 J and reserve 120 J. The telemetry estimate is E=5Δt+40Δdistance+4|Δyaw|. Coefficients are assumptions, not measured power.

Gazebo uses two differential-drive robots (wheel radius 0.08 m, track 0.34 m), 1 ms physics steps, and a conservative 0.25 m envelope. Nominal wheel kinematics: v=r(ωR+ωL)/2; angular velocity=r(ωR−ωL)/track. The controller uses pose feedback with bounded proportional heading/distance control. LiDAR has 361 rays, ±π, 10 Hz and 0.01 m assumed Gaussian noise. Wheel odometry and TF are compared to independently published model pose. The fault supervisor inhibits velocity on reported motor failure, missing scan delivery or missing heartbeat; fresh inputs and explicit reset are required.

## 4. Experimental protocol and results

The original frozen protocol and raw result links remain separate from resource sensitivity and external evaluation. All attempts, including timeouts, count in denominators. Paired differences use 1,000 deterministic bootstrap resamples; intervals are descriptive for these artificial cases, not population guarantees.

- V1: 24 seeded maps, both recovery policies 64/84 tasks; audit showed five unreachable matchings and three blocked transfers per policy. On 144 small bounded problems CBS matched the independent optimum; priority was valid but 12 cases had higher cost.
- Frozen V2: 180 fixed-goal cases, 240 mission cases, 1,080 total policy attempts. CBS 87/180 versus priority 132/180. Difference −25 percentage points (paired 95% interval −31.11 to −18.33 pp). p50/p95 wall time: CBS 20.75/304.14 ms, priority 9.05/60.55 ms. For the 87 shared solved cases the cost difference was −2.75 (interval −4.40 to −1.46); makespan difference 0.011 (−0.080 to 0.126). This does not imply CBS is inferior without the tested resource limits.
- Mission: CBS 138/240, priority 139/240, stop-all 1/240. Credited tasks 927/1434, 934/1434, 201/1434. CBS minus priority full-mission difference −0.42 pp (−1.25 to 0 pp); CBS minus stop-all +57.08 pp (50.0 to 63.33 pp). After actual fault injection CBS completed 137/159, priority 138/160, stop-all 0/159. Fault denominators vary with early termination.
- Held-out seed 2028: CBS 17/36 versus priority 27/36 fixed-goal cases; both completed 39/78 missions. Held-out results were not used to select parameters.
- Sensitivity rerun: 87, 90, 87, 95 CBS solutions at (350 ms/150), (350/600), (1000/150), (1000/600), respectively. Priority 132 at each deadline. Larger budgets recovered eight solutions but did not close the gap.
- Gazebo stage 4: 790 samples, final errors 0.040 and 0.039 m, minimum sampled inter-robot clearance 0.194 m. Stage 5 corrected the wheel contact approximation after a failed odometry test without relaxing tolerances; 1,772 synchronized samples passed with maximum position error 0.058 m.
- Stage 6: seven charging scenarios plus boundary/tamper tests; 791 Gazebo pose samples produced estimated consumption 237.44 J and 204.15 J. No physical charging or electrical measurement claim.
- Stage 7: three simulated faults detected in 0.041, 0.304, 0.341 s; stopping distances 0.0082, 0.0608, 0.0682 m, respectively. All required explicit reset and movement recovery. Local command transport remained available.

![Comparison of recorded fixed-goal and mission completion counts](evidence/results.svg)

External benchmark subset: [run 49179561764](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49179561764) completed 48 attempts on the official empty-16-16 and random-32-32-10 maps. Both policies solved 24/24 cases. CBS p50/p95 = 2.68/29.18 ms; priority = 6.74/25.19 ms. The result does not generalize to the whole benchmark. All input archive SHA-256 fingerprints, URLs and protocol are recorded in [external-summary.json](evidence/external-summary.json). Four-neighbor motion is used; published octile distances are not compared to our unit-cost routes. Raw per-case results are retained in the linked CI artifact.

## 5. Interpretation and limitations

The fixed-goal study exposes a coverage/cost tradeoff; the mission study's matching and transfer stages dominate many outcomes. The independent audit found no evidence that the original equal completion rates were fabricated or due to a CBS error. The evidence supports a bounded, simulation-only prototype. It does not demonstrate state-of-the-art MAPF performance, continuous collision guarantees, hardware reliability, measured electrical energy, calibrated battery chemistry or a physical digital twin. Ground-truth feedback and synchronized simulated observations are deliberate simplifications. Charging is simulated in the separate sequential scheduler. The injected motor fault is a health indication, not mechanical breakage. Browser and Python parity is tested on the 12 original controlled reports, not all possible inputs.

## 6. Reproduction and interview walkthrough

Run python -m unittest discover -s tests -v, python experiments.py, python scale_v2.py, python sensitivity_v2.py, and python energy_experiments.py on a supported Linux system. Run the ROS/Gazebo workflows for actual simulation evidence. Open the browser viewer using python -m http.server 8000; edit a scenario, run three policies, seek to the fault, inspect task/energy outcomes, export and reimport. Discuss the lower bounded CBS coverage, lower paired cost, and the negative results before showing fault recovery.

The evidence ledger [verified-summary.json](evidence/verified-summary.json) stores exact CI-log summaries and commit/run provenance. Raw archives are linked through those run IDs and may expire according to GitHub retention; scripts reproduce the protocol, but wall deadlines can change outcomes across runners. [Stage 8 actual interface capture and test artifact](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49179174399) shows the implemented UI. See the [source ledger](source-ledger.md) for references [1]–[7] and inspection scope. No external map or third-party asset is relicensed as project MIT content.

## 7. Prospective supplementary energy experiment (gate 71)

The hypothesis, fixed seeds, comparison, 120 matched pairs and decision rule were committed to main at `ee9f733e815c3be0f249af3f891f0955f14aa608` before any execution. [Preregistered protocol](preregistered-energy-hypothesis.json). [First run 49286577503](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49286577503) returned 101/120 completed low-energy missions (120 abstract units) and 114/120 high-energy missions (240 units), difference +10.83 percentage points, paired 95% bootstrap interval +5.83 to +16.67 pp, zero timeouts. The preregistered criterion was at least +20 pp and a positive lower confidence limit. It was not met; the hypothesis is not supported. No pairs were excluded. Transfer-energy failures fell from 13 to zero; four unreachable matchings, one blocked transfer and one blocked goal persisted in both arms. The dependency-lock rerun 49287029043 reproduced the summary exactly. This experiment is independent of, and does not replace, the original 1,080-run study. The first run is the primary result. [Recorded results](evidence/prospective-summary.json).

## 8. Final evidence review and reproducibility limits

A separate diagnostic sweep of 1,080 attempts recorded 583 failures: 141 fixed-goal planning, 41 transfer planning, 159 fault response (including the intentionally stopped baseline), 237 assignment, 2 initial planning and 3 recovery execution. These are not pooled with the frozen results. The independent verifier still runs on returned mission traces. In the browser, all scenarios and supported JSON fields, including nested metadata, and selected scenario/policy survive export, import and a second export with exact equality.

We downloaded the original frozen artifact 16698274800 (run 49167959275) and locked repeat artifact 16749694602 (run 49287029121). The controlled replay, seeded benchmark and independent audit JSON are identical. Strictly comparing every non-timing field of the scale study found 80 differing fields, originating in five CBS attempts (planner-035, -036, -103, -106, -130) changing from search-limit to wall timeout; planner success counts and all mission results remain unchanged. This reflects a real limit of wall-clock bounded reproducibility. It is not permissible to remove timeout status or replace the original archive. A first paired repetition failed (49286775173); the two subsequent dependency-validation runs passed within-run full non-timing equality (49287029121 and 49287581743). The archived-original mismatch is retained; gate 18 remains unproven. [Exact archive comparison evidence](evidence/final-evidence-review.json).

Locked dependency validation reproduced the 847 recorded ROS/native package versions, 42 Chromium native packages, four Python browser dependencies, CPython 3.12.16, Node 22.23.5, Chromium 143.0.7499.4 and Gazebo Harmonic 8.15.0. The standard runner OS is not represented as a bit-for-bit immutable snapshot. The locked ROS integration passed, and the Gazebo tests recorded 793 movement samples, 1,818 synchronized odometry samples, 0.202 m minimum sampled robot separation, and all three simulated fault recoveries (maximum stopping distance 0.06744 m). All original acceptance tolerances were retained. The locked environment does not guarantee identical wall-clock scheduling.

The locked sensitivity rerun 49288274205 exposed a timer-boundary race: the alarm arrived while the one-shot timer was being cancelled, escaping the inner exception handler. The exception boundary now includes timer arming and disarming; an expired attempt is retained as a timeout. Elapsed time at or beyond the unchanged deadline also counts as a timeout. A targeted regression injects this exact race and checks restoration of the signal handler. This corrects the runtime harness without changing the frozen data, deadlines, node bounds or success criteria.
