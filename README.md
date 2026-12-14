# Swarm Resilience Lab

[![Research validation](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/workflows/ci.yml)

Simulation-first research prototype for autonomous warehouse robot coordination under a stopped-robot fault. Compare conflict-based search (CBS), fixed-priority planning and stop-all with identical tasks and energy assumptions.

## Quick start

Python 3.10+; no runtime packages or accounts.

```sh
python -m unittest discover -s tests -v
python experiments.py
python -m http.server 8000
```

Open http://localhost:8000. The repository includes the generated four-scenario replay, so the static viewer can also be hosted directly. The web viewer replays computed JSON experiment traces and runs bounded local planning in a Web Worker for user-defined scenarios. Play, seek, switch scenarios/policies, import full experiment JSON and export the selected report.

For an executable API example: `python planner_example.py` (runs both planners and independently validates the paths).

## Architecture

- planner.py: space-time A*, bounded CBS, priority planning, vertex and edge-swap conflict checks.
- simulation.py: exact bitmask task allocation, abstract energy reserve, synchronous execution, fault recovery, failed-task reassignment and independent trace invariants.
- experiments.py: four deterministic scenarios under three policies, with a committed, reproducible replay.
- benchmark.py: seeded paired trials across 2–5 robots, three obstacle densities, and varying energy budgets.
- index.html, app.js, style.css: interactive, mobile-capable experiment replay.
- tests/: regression tests, independent exhaustive small-path oracle and permutation reference.
- browser_test.py: Chromium tests, including imports, exports, playback and responsive layouts.

## Research question and method

Can fault-aware replanning and task reassignment preserve mission completion after a robot stops, without collisions or violating an abstract energy reserve?

The paired comparison uses identical maps, tasks, initial energy and fault events. Stop-all uses CBS for initial planning and halts at the fault. Priority and CBS replan survivors and attempt to transfer the interrupted task. Assignment minimizes summed shortest-path distance subject to an energy lower bound; it does not globally optimize joint routes and energy. The grid is four-connected; a move consumes 10 abstract units, waiting consumes 1, reserve is 10. Failed robots remain obstacles. Recovery task transfer is sequential, and all other robots are stationary obstacles during the transfer.

Four designed maps: aisle crossing, shelves, congestion and low energy. Report completion, ticks, energy and outcome. Planner expansion counts have different meanings across policies. Experiments are deterministic and each generated trace is checked for unique occupancy, edge swaps, legal motion, energy accounting, reserve, stationary failed robots and completion. Imported browser data receives bounded structural validation; it is not independently certified by the viewer.

## Controlled experiment evidence

The first GitHub Actions run ([49166065496](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49166065496), commit `eeea78441d4eebe98f6e8853513f2f4fd2fca432`) passed 22 Python tests, eight Chromium tests and all 12 trace checks.

| Scenario | CBS completed | Priority completed | Stop-all completed |
| --- | ---: | ---: | ---: |
| Aisle crossing | 2/2 | 2/2 | 0/2 |
| Warehouse shelves | 3/3 | 3/3 | 2/3 |
| Congested aisles | 3/3 | 3/3 | 0/3 |
| Low energy | 1/2 | 1/2 | 0/2 |

Both recovery policies completed 9/10 tasks across these designed cases, compared with 2/10 for stop-all. In this particular suite CBS did not outperform priority. The low-energy result illustrates that the reserve constraint can prevent a recovered mission from completing; neither policy silently violates the reserve.

## Seeded experiment protocol

```sh
python benchmark.py --seed 2026 --cases 24 --output benchmark-results.json
```

The default sweep covers 72 policy runs on 7×7 grids, using 2–5 robots, three obstacle densities, discrete energy budgets and one scheduled stopped-robot fault per case. Each policy receives the same initial conditions per case. Outcomes that hit a search bound or fail assignment remain in the denominator. A fault scheduled after mission termination is not counted as injected. Completion after a fault is reported with its own denominator; different policies may actually inject different numbers of faults. Mean ticks and energy include incomplete missions, and should not be interpreted as unconditional efficiency rankings. Import the generated benchmark JSON into the viewer to inspect individual traces. The results describe this artificial sample only, not statistical or physical safety guarantees.

## V2 ROS integration and additional experiments

See [ROS interface and runtime instructions](docs/ros-stage3.md) and [supplementary CBS resource sensitivity protocol](docs/sensitivity-v2.md). The [frozen acceptance contract](docs/v2-acceptance.md) and original experiment protocol are unchanged.

See [Gazebo warehouse physics and acceptance criteria](docs/gazebo-stage4.md).

See [instrumented robot and sensor verification](docs/gazebo-stage5.md).

See [energy accounting and exclusive charging](docs/energy-stage6.md).

See [simulation fault injection and recovery interlock](docs/fault-stage7.md).

See [interactive browser planner and acceptance tests](docs/web-stage8.md).

See [academic technical report](docs/academic-report.md) and [source ledger](docs/source-ledger.md).

**[Live interactive demo](https://emirhankaya-afk.github.io/swarm-resilience-lab/)** — [verified public browser and file-hash evidence](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49282926573). The first published main revision passed 17 browser checks; the release workflow rechecks the accepted revision. See [release acceptance](docs/release-stage10.md) and [current public verification runs](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/workflows/live-verification.yml).

## Prospective experiment

A new hypothesis was [preregistered on main](docs/preregistered-energy-hypothesis.json) before execution. In 120 matched pairs, CBS full mission completion increased from 101/120 to 114/120 (+10.83 pp; paired 95% interval +5.83 to +16.67 pp). The predicted minimum +20 pp was **not supported**. [First experiment](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49286577503) and [recorded summary](docs/evidence/prospective-summary.json). The frozen original results remain unchanged.

## Final evidence review

[Failure-stage audit](docs/evidence/final-evidence-review.json): 1,080 supplementary attempts, 583 failures explicitly localized to their stage. Full JSON round-trip preserves all scenarios, policies, supported fields and selected scenario. The original frozen archive is not replaced: its 12 controlled traces, 72 seeded runs and audit records match the new run exactly, while five of the original 1,080 planner/mission outcomes changed from CBS search-limit to wall timeout. Strict original-archive reproducibility (gate 18) remains unproven despite two same-environment repeated-run comparisons passing. No timeout or result is discarded.

The locked dependencies passed [regression and local browser checks](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49287581743), [ROS transport](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49287581567) and [Gazebo sensor, energy and fault tests](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49287581662). Public re-verification is required on the accepted main revision.

## Verification

Run the unit tests and regenerate the replay. CI verifies that the committed replay is reproducible, executes the seeded sweep, and runs Chromium smoke tests. The workflow artifact contains both replay files. See the [dependency lock](docs/dependency-lock.md). For locked browser tests on Ubuntu 24.04 amd64:

```sh
bash dependencies/install-browser.sh
python browser_test.py
```

## Limitations

Discrete grid, perfect localization, synchronized ticks, one instantaneous stop and simplified energy units. The ROS/Gazebo tests are simulation-only; no physical safety certification, calibrated battery chemistry, electrically coupled charging or hardware validation. Bounded planning failure is not proof of global infeasibility. Small designed experiments do not establish statistical superiority or field performance. Follow-on research: larger randomized studies, communication delays, realistic dynamics and hardware-in-the-loop validation.

CBS is established: Sharon et al., *Conflict-based search for optimal multi-agent pathfinding*, Artificial Intelligence 219 (2015), DOI: 10.1016/j.artint.2014.11.006. No claim of inventing CBS or globally optimal fault recovery.

## License
MIT. See LICENSE.
