# Stage 10 — public demo acceptance

The public static demo uses GitHub Pages, without a paid backend. The repository is public and the owner must enable **Settings → Pages → Build and deployment → Deploy from a branch → main → / (root) → Save**. Configuration URL: https://github.com/emirhankaya-AFK/swarm-resilience-lab/settings/pages .

Expected site: https://emirhankaya-afk.github.io/swarm-resilience-lab/ . Do not claim it is live until the public release verification passes.

The local release preflight verifies exact HTTP-served bytes for six static files and runs the existing 14 Chromium checks; it is not a public deployment test. The separate public verification workflow requires the actual Pages build commit to equal main, all six served assets to match the tested source, and every browser test to pass against the public URL. It includes custom planning, fault recovery, replay/reset, import/export, mobile viewport and keyboard interactions. A failure or unconfigured Pages is not a pass. No acceptance-contract requirement is removed.

After Pages is enabled and main has built, trigger the live workflow on the candidate branch (or update docs/live-ready.json to initiate the branch test). Merge the candidate only after local and public tests succeed. Verify the public build again for the accepted main revision; record the actual live run and apply the unchanged 100-point evidence contract only then. Missing evidence earns zero. No physical hardware validation is implied.

## Initial live evidence

Pages deployment 49282432212 succeeded. Public verification run [49282926573](https://github.com/emirhankaya-AFK/swarm-resilience-lab/actions/runs/49282926573) checked build commit d9683bf7f701f2b38cfe75bbf7dc683d3a159f5a, all six static file SHA-256 hashes and 17 live Chromium tests. The release candidate has the same static bytes. The accepted main commit must still pass the separate final public verification. Annotated actual screenshots are included in the browser-test artifacts. No public result is inferred from a local run.
