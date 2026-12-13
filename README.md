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

Open http://localhost:8000. The web viewer replays computed JSON experiment traces rather than executing a planner in the browser. Play, seek, switch scenarios/policies, import full experiment JSON and export the selected report.

## Architecture

- planner.py: space-time A*, bounded CBS, priority planning, vertex and edge-swap conflict checks.
- simulation.py: exact bitmask task allocation, abstract energy reserve, synchronous execution, fault recovery, failed-task reassignment and independent trace invariants.
- experiments.py: four deterministic scenarios under three policies.
- index.html, app.js, style.css: interactive, mobile-capable experiment replay.
- tests/: regression tests, independent exhaustive small-path oracle and permutation reference.
- browser_test.py: Chromium tests, including imports, exports, playback and responsive layouts.

## Research question and method

Can fault-aware replanning and task reassignment preserve mission completion after a robot stops, without collisions or violating an abstract energy reserve?

The paired comparison uses identical maps, tasks, initial energy and fault events. Stop-all uses CBS for initial planning and halts at the fault. Priority and CBS replan survivors and attempt to transfer the interrupted task. Assignment minimizes summed shortest-path distance subject to an energy lower bound; it does not globally optimize joint routes and energy. The grid is four-connected; a move consumes 10 abstract units, waiting consumes 1, reserve is 10. Failed robots remain obstacles. Recovery task transfer is sequential, and all other robots are stationary obstacles during the transfer.

Four designed maps: aisle crossing, shelves, congestion and low energy. Report completion, ticks, energy and outcome. Planner expansion counts have different meanings across policies. Experiments are deterministic and each generated trace is checked for unique occupancy, edge swaps, legal motion, energy accounting, reserve, stationary failed robots and completion. Imported browser data receives bounded structural validation; it is not independently certified by the viewer.

## Verification

Run the unit tests and regenerate the replay. CI runs the same steps plus Chromium smoke tests. For local browser tests:

```sh
python -m pip install playwright==1.57.0
python -m playwright install chromium
python browser_test.py
```

## Limitations

Discrete grid, perfect localization, synchronized ticks, one instantaneous stop and simplified energy units. No physical safety certification, battery chemistry, charging dynamics, ROS integration, continuous vehicle dynamics or hardware validation. Bounded planning failure is not proof of global infeasibility. Small designed experiments do not establish statistical superiority or field performance. Follow-on research: larger randomized studies, communication delays, realistic dynamics and hardware-in-the-loop validation.

CBS is established: Sharon et al., *Conflict-based search for optimal multi-agent pathfinding*, Artificial Intelligence 219 (2015), DOI: 10.1016/j.artint.2014.11.006. No claim of inventing CBS or globally optimal fault recovery.

## License
MIT. See LICENSE.
