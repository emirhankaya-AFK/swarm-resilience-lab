# Stage 2 execution parameters

The frozen protocol is unchanged. Before executing the expanded study, the per-policy deadline is set to 350 ms in both strata and CBS's additional node cap to 150. This is a deliberately bounded CI stress test, not an unlimited-runtime competition. All timeouts count as unsuccessful attempts; a mission interrupted by the deadline has unknown partial progress, so its credited completed-task count is conservatively zero. Only returned mission traces are independently verified. No timeout is described as an independently verified trace.

The 180 planner cases cycle the full 3 x 4 x 3 size/robot/density factorial five times; alternating replicates use opposing goals across the grid. The 240 mission cases cycle the 3 x 3 x 3 factorial, with low/medium/high initial energy budgets and faults at ticks 1/3/5. Seeds 2026, 2027, 2028 are assigned in advance by replicate index; 2028 is held out from any outcome-based tuning. Policy order rotates per case. The same input and horizon are used within each pair. Planner elapsed time measures the planning call; mission elapsed time measures the complete simulation call (not just its planner). Verification and diagnostics occur outside that interval.

Report p50/p95 over all attempts, including timeouts. Mean cost/makespan for each policy includes its solved attempts only; paired cost differences include only cases solved by both. Paired bootstrap intervals are descriptive (1,000 resamples, fixed seed), not population-level statistical guarantees. Raw results and every outcome are retained in the CI artifact. Python 3.12 on Ubuntu 24.04 is the reference runner. Use Linux/WSL for the POSIX alarm deadline.

```sh
python scale_v2.py --output scale-v2-results.json
```

No assertion of CBS superiority is made. No result-based case deletion or seed selection is permitted.
