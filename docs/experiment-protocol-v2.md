# Preregistered V2 experiment protocol

Research question: under matched inputs, do bounded CBS and fixed-order reservation planning differ in solution quality, completion, runtime or fault recovery? No expected winner is stipulated.

Stage 1: audit the unchanged 2026 seed, 24-case V1 benchmark. Independently enumerate all two-agent endpoint combinations on a 2x2 grid at horizon 4; compare feasibility and minimum sum-of-arrival cost. Independently validate solved routes. Diagnose assignment failures using graph matching before and after energy filters; diagnose transfer failures from the final surviving positions, stopped robot and reserve budget. Do not tune the baseline to favor CBS.

Stage 2: retain every outcome. Planner-only stratum: 180 deterministic cases across sizes 12, 20 and 32, agents 4, 8, 12 and 16, three obstacle densities, seeds 2026/2027/2028; identical fixed goals and horizon for both algorithms. Mission stratum: 240 cases across sizes 12, 20 and 32, agents 4, 6 and 8, three obstacle densities, varying energy budgets and fault ticks; CBS, priority, stop-all. Total 1,080 policy runs. Use seeds 2026/2027 for development and 2028 as held-out (no outcome-based tuning). Balanced factorial cycling is deterministic, not a representative sample of real warehouses.

Use per-policy wall-clock time measured on the same runner, record timeouts as failures (never drop them), equal wall-time limits for policies in a stratum; CBS node bounds are additional explicit algorithm limits. Measure solution cost, makespan, mission completion, energy, and time; do not compare heterogeneous node counts as equivalent work. Report all attempts, paired solved-only quality comparisons and their sample sizes, medians/p95, paired uncertainty intervals from deterministic bootstrap, and per-stratum outcomes. Report allocation and recovery failure categories separately. No statistically universal or physical-world claim.

External MAPF benchmark and physical simulation evaluation remain later gates. V1 and V2 results are not silently pooled.
