# Supplementary CBS resource-limit experiment

The original 1,080-run study, acceptance contract, code and results are unchanged. This separate fixed-goal experiment reuses all 180 planner cases from the frozen generator, with the identical horizon and endpoints. Before execution, the additional factorial is fixed at 350/1000 ms and 150/600 CBS high-level nodes. Priority is rerun at both deadlines as a reference. Total 1,080 additional attempts, rotated configuration order, independent path validation, all failures retained. Report marginal changes in solved count, paired status transitions and p50/p95 wall time. Check for contradictions between a CBS infeasible verdict and a validated priority solution at the same horizon; any such case requires investigation, not silent removal. Hardware timing variability can affect wall-deadline outcomes. This is a resource sensitivity test, not a claim of universal CBS superiority.

Run: python sensitivity_v2.py. The raw artifact is sensitivity-v2-results.json.

## Recorded supplemental results (run 49168715181)

All 1,080 additional attempts completed with every outcome retained. [CI evidence and raw artifact](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49168715181), commit 0f972ac6f0a359c121804f7c1b76b7edceeb3e60. The original 1,080-run study remains separate.

| Configuration | Solved / 180 | Node limit | Wall timeout | Infeasible within horizon | p95 ms |
|---|---:|---:|---:|---:|---:|
| CBS 350 ms / 150 nodes | 87 | 41 | 5 | 47 | 253.37 |
| CBS 350 ms / 600 nodes | 90 | 15 | 28 | 47 | 350.74 |
| CBS 1000 ms / 150 nodes | 87 | 45 | 1 | 47 | 254.41 |
| CBS 1000 ms / 600 nodes | 95 | 32 | 6 | 47 | 968.51 |
| Priority 350 ms | 132 | n/a | 0 | n/a | 50.90 |
| Priority 1000 ms | 132 | n/a | 0 | n/a | 50.73 |

Priority had 48 priority failures at each deadline. The larger node budget alone recovered 3 cases, the larger deadline alone recovered none, and both together recovered 8 with no losses against the rerun baseline. No CBS infeasibility verdict contradicted a validated priority solution in the checked pairs. A larger budget can improve CBS coverage but does not close the gap here; runtime and search bounds interact. Time values vary by runner; no change to original study results or acceptance gates is made.
