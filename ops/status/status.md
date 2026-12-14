# Backup AI status

Generated 2026-12-14 16:02 La Paz (2026-12-14T20:02:07Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.5 | 3.0 |
| plan10.yml | manual-only | 738.3 | - |
| plan11.yml | manual-only | 294.2 | - |
| plan15.yml | manual-only | 618.3 | - |
| plan16.yml | manual-only | 608.7 | - |
| plan17.yml | manual-only | 608.7 | - |
| plan18.yml | manual-only | 589.0 | - |
| plan19.yml | running | 4.5 | 3.0 |
| plan20.yml | manual-only | 286.9 | - |
| plan21.yml | ok | 23.9 | 30.0 |
| plan22.yml | manual-only | 288.1 | - |
| plan23.yml | running | 5.0 | 3.0 |
| plan24.yml | failed | 19.1 | 30.0 |
| plan26.yml | manual-only | 121.4 | - |
| plan27.yml | manual-only | 5.4 | - |
| plan28.yml | ok | 5.5 | 28.4 |
| plan29.yml | manual-only | 121.4 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 619.4 | - |
| probe19.yml | manual-only | 449.9 | - |
| probe22.yml | manual-only | 294.2 | - |
| probe27.yml | manual-only | 126.3 | - |
| tradebot-scan.yml | ok | 4.2 | 26.5 |
| tradebot-settle.yml | ok | 11.8 | 26.0 |
| trial-scan-backstop.yml | ok | 4.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T20:01:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-14T19:25:20Z | 0.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 290.9 | - |
| research/results | info | 2026-12-14T19:10:08Z | 0.9 | - |
| trial | ok | 2026-12-14T08:16:10Z | 11.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed run**

**1. Artifact upload failed**  
*Log:* `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
*Cause:* The `actions/upload-artifact` step was given a path containing `..`, which GitHub Actions no longer permits.  
*Next step:* Change the `path` input to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` won’t work either—use a path inside the workspace or set `PLAN24_STORE` to a subdirectory of the workspace).

**2. Git push rejected on first try**  
*Log:* `! [rejected] HEAD -> main (fetch first)` followed by a successful rebase and push on retry.  
*Cause:* Another job or run pushed to `main` between the time this run fetched the repo and when it tried to push. The script’s retry loop handled it, so the commit eventually landed.  
*Next step:* No code change needed—the retry logic worked. If you want to avoid the noise, ensure only one scheduled run writes to `main` at a time (e.g. add `concurrency` to the workflow).

**Note:** The workflow shows “failed” because the artifact-upload step errored; the later git commit/push succeeded after retry. Fix the artifact path and the run should go green.
