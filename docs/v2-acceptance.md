# V2 acceptance contract — frozen before implementation

Each numbered gate is worth one point, awarded only for its linked evidence. All points require actual evidence on an accepted commit; missing, failed or unavailable evidence earns zero. This contract supersedes provisional V1 scores. No requirement is waived retroactively; any scope change requires explicit user approval and a versioned record. A simulation-only system is not a physically validated digital twin. No hardware purchases, paid services, unrelated repositories or new automation infrastructure.

## Career contribution (25 points)
1. English project overview states the research question and limitations.
2. Clean-environment core installation succeeds using documented instructions.
3. Clean-environment experiment command reproduces the committed baseline.
4. Clean-environment ROS installation instructions pass in CI.
5. Documented Gazebo launch starts an actual world in CI.
6. Architecture diagram matches implemented components.
7. Planner API examples are executable.
8. ROS topic contract matches observed message types.
9. ROS service contract matches observed request/response.
10. TF frame diagram is verified by transform lookup.
11. SDF/URDF robot geometry is documented with SI units.
12. Sensor configuration and model assumptions are documented.
13. Controller gains and motion constraints are documented.
14. Energy parameters and derivation are documented.
15. Fault taxonomy and recovery state machine are documented.
16. Experiment protocol is versioned before the main sweep.
17. Raw experiment records are available with commit provenance.
18. Reproduction script regenerates non-timing experiment fields.
19. At least one annotated screenshot from the actual interface is included.
20. At least one actual ROS/Gazebo simulation screenshot or recorded trace is included.
21. Academic report contains problem definition, methods and research questions.
22. Academic report contains actual numerical results and uncertainty.
23. Academic report references only inspected sources, with source ledger.
24. Limitations, negative results and physical validation boundary are explicit.
25. A concise interview walkthrough demonstrates the implemented workflow.

## Technical depth (20 points)
26. All original planner regression tests pass.
27. Independent exhaustive two-agent oracle covers at least 100 endpoint combinations.
28. CBS matches oracle feasibility and minimum arrival-cost on all bounded small cases.
29. Priority baseline paths pass an independent path validator.
30. Independent assignment matching reference covers all original 24 seeded cases.
31. All original failed assignment/transfer cases are diagnosed with evidence.
32. Planner benchmark isolates fixed goals from assignment.
33. At least 1,000 paired-policy runs execute, including maps >=32x32 and >=12 robots in planner-only cases.
34. Wall-clock solve time is recorded per policy, with p50/p95 and explicit timeouts.
35. Cost and makespan are recorded for solved plans; failures remain in denominator.
36. ROS 2 Jazzy publisher/subscriber integration passes.
37. ROS service round-trip passes.
38. Actual Gazebo Harmonic world loads and simulation clock advances.
39. Differential-drive command changes simulated pose within specified tolerance.
40. Simulated LiDAR observes a known obstacle within specified tolerance.
41. Simulated odometry and TF are checked against simulator pose.
42. Multi-robot execution verifies geometric clearance, not merely grid occupancy.
43. Energy accounting is checked against documented numerical reference.
44. Charging and reserve rules pass boundary tests.
45. Motor, sensor and communication fault injection each pass recovery/safe-stop tests.

## Real usage value (20 points)
46. Existing 12 controlled mission traces reproduce and verify.
47. Existing 72 seeded policy runs reproduce and verify.
48. New mission sweep verifies every returned trace against occupancy and transitions.
49. Each failed run includes stage-specific status and diagnostic evidence.
50. Assignment failure distinguishes unreachable matching from energy restrictions.
51. Transfer failure distinguishes blocked paths from energy restrictions and planning bounds.
52. No verified trace violates energy reserve.
53. No verified trace contains vertex collisions or edge swaps.
54. Faulted robot remains stationary after stop in verified traces.
55. Recovery is tested with blocked goals and no survivors.
56. Interactive simulator accepts a valid custom map.
57. Interactive simulator accepts custom robot starts and tasks.
58. Interactive simulator executes both planners, not just preset replay.
59. User can inject a stopped-robot fault and see resulting state changes.
60. User can inspect per-robot energy and mission events.
61. User can compare outcomes and cost across policies.
62. Exported results can be reopened without loss of supported data.
63. Invalid/oversized imports fail safely.
64. Keyboard-only workflow covers plan, replay and export.
65. Mobile viewport passes functional tests without horizontal overflow.

## Originality (15 points)
66. Literature comparison includes the original CBS paper.
67. Literature comparison includes a documented prioritized-planning reference.
68. Literature comparison includes a documented public MAPF benchmark.
69. Literature comparison includes a documented multi-robot simulation reference.
70. Comparison table distinguishes existing methods from project-specific contribution.
71. Research hypothesis and paired comparison rules are preregistered.
72. Fixed-goal congestion cases separate planning effects from assignment effects.
73. Energy-stratified mission trials isolate assignment and transfer constraints.
74. Fault timing is varied independently of policy.
75. Multiple predetermined seeds are included without outcome-based selection.
76. Results include per-stratum effect sizes and paired uncertainty intervals.
77. A held-out seed group is evaluated without tuning on its outcomes.
78. At least one external benchmark subset is evaluated with source/version recorded.
79. Ablation compares recovery enabled versus stop-all under identical initial conditions.
80. Research contribution is stated narrowly with evidence, including ties or adverse outcomes; no novelty or superiority is presumed.

## Zero-cost sustainability (10 points)
81. No new paid account or physical equipment is purchased.
82. Standard public-repository CI runs succeed without paid runners.
83. Core dependencies are standard-library only.
84. Test/simulation dependencies and versions are documented and reproducible.
85. Repository includes an appropriate open-source license.
86. Third-party asset and dataset provenance/license register is complete.
87. CI permissions are least privilege and no credentials are committed.
88. Large runs have enforced compute bounds and retained timeout records.
89. Web deployment requires no paid backend or database.
90. Reproducible local commands remain available independently of hosted services.

## Live demo (10 points)
91. Public static demo URL returns HTTP 200.
92. Deployed revision matches accepted source commit.
93. Live scenario loading passes.
94. Live interactive planning passes.
95. Live fault injection/recovery passes.
96. Live replay, seek and reset pass.
97. Live export/import round-trip passes.
98. Live desktop and mobile browser checks pass.
99. Live accessibility keyboard checks pass.
100. README links to verified deployment and live test evidence.

**Hard gate:** no phase is complete until its required tests pass and its validated revision is merged to main. Physical testing is explicitly out of scope; simulation validation may satisfy only the gates stated above. ROS/Gazebo must pass an actual environment probe before implementation of stage 3; failure requires user approval of a free alternative, not relabeling the original gates.
