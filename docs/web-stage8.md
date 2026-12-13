# Stage 8 — interactive, offline browser planner

A dependency-free Web Worker executes bounded CBS, fixed-priority planning and the stop-all baseline on user-defined maps. Maximum 16×16 cells, six robots, horizon 50, CBS high-level cap 300, 500,000 low-level expansions per policy, and an eight-second worker deadline. No remote API, no hardware control. This is a second implementation of the discrete mission model, not Gazebo running in the browser.

The editor accepts dimensions, walls, starts, tasks, energy and an optional stopped-robot fault. Results reuse the verified replay viewer; the comparison includes initial plan sum-of-arrival cost and planning/simulation wall time when computed locally. The exported document contains the whole scenario and reports, plus the selected report for backward compatibility. The viewer preserves old fixtures and rejects invalid imports; imported results are not evidence of physical execution.

Acceptance: retain all existing browser tests unchanged; compare the JavaScript engine exactly against the 12 original Python reports excluding new timing and initial-plan-cost fields; validate custom map, policy comparison, fault, replay/reset, export/import round-trip, invalid inputs and keyboard/mobile interaction in Chromium. Store an actual interface screenshot as a CI artifact. No original study or quality gate changes.

First Chromium run 49178958221 passed all six Node tests but the full-page screenshot triggered a temporary zero-size canvas and a negative-radius exception. The renderer now defers drawing for nonpositive usable dimensions and observes size changes. Added a hide/restore regression test; all previous assertions remain intact.
