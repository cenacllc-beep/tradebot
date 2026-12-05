# Backup AI status

Generated 2026-12-05 14:22 La Paz (2026-12-05T18:22:42Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- live20.yml: no run for 7.8 h (schedule allows 3.0 h)
- plan21.yml: no run for 41.4 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 7.8 | 3.0 |
| plan10.yml | manual-only | 520.6 | - |
| plan11.yml | manual-only | 76.5 | - |
| plan15.yml | manual-only | 400.6 | - |
| plan16.yml | manual-only | 391.1 | - |
| plan17.yml | manual-only | 391.1 | - |
| plan18.yml | manual-only | 371.4 | - |
| plan19.yml | ok | 7.8 | 3.0 |
| plan20.yml | manual-only | 69.2 | - |
| plan21.yml | stale | 41.4 | 30.0 |
| plan22.yml | manual-only | 70.4 | - |
| plan23.yml | ok | 0.4 | 3.0 |
| plan24.yml | failed | 0.4 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 401.8 | - |
| probe19.yml | manual-only | 232.2 | - |
| probe22.yml | manual-only | 76.6 | - |
| tradebot-scan.yml | ok | 4.9 | 26.5 |
| tradebot-settle.yml | ok | 17.0 | 26.0 |
| trial-scan-backstop.yml | ok | 5.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T17:53:08Z | 0.5 | 6 |
| research/data/plan19 | ok | 2026-12-05T15:25:20Z | 3.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 73.3 | - |
| research/results | info | 2026-12-03T14:59:39Z | 51.4 | - |
| trial | ok | 2026-12-05T01:23:51Z | 17.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Jobs**

---

### 1. `live20.yml` — **stale** (no run for 7.8 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler latency, a recent workflow edit that reset the schedule, or the workflow file being temporarily disabled.  
**Next step:** Open the workflow run history in the Actions tab; if the last run is >3 h ago, manually trigger a run (Run workflow button) to verify it still works. If it runs fine, the scheduler will usually catch up on its own.

---

### 2. `plan21.yml` — **stale** (no run for 41.4 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduled trigger missed its window. The longer gap suggests it may have been missed for more than one cycle.  
**Next step:** Check the workflow’s last successful run timestamp. If it’s >30 h old, manually trigger a run. If that succeeds, monitor the next scheduled cycle; if it misses again, inspect the workflow’s `on.schedule` cron expression for correctness.

---

### 3. `plan24.yml` — **failed** (latest run error)
**Likely cause:** The `actions/upload-artifact` step failed with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which GitHub Actions rejects. The subsequent git commit/push succeeded after a rebase, but the job status remains failed because the artifact upload step errored.  
**Next step:** Edit the workflow (or the composite action it calls) to use an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use `${{ runner.temp }}/plan24_store`). Re-run the workflow after the fix.

---

**Note:** All three issues are on GitHub-hosted runners; nothing here indicates a problem on your local PC.
