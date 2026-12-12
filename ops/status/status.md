# Backup AI status

Generated 2026-12-12 12:24 La Paz (2026-12-12T16:24:42Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 7.0 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)
- research/data/plan19 last committed 7.0 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.4 | 3.0 |
| plan10.yml | manual-only | 686.6 | - |
| plan11.yml | manual-only | 242.6 | - |
| plan15.yml | manual-only | 566.7 | - |
| plan16.yml | manual-only | 557.1 | - |
| plan17.yml | manual-only | 557.1 | - |
| plan18.yml | manual-only | 537.4 | - |
| plan19.yml | stale | 12.3 | 3.0 |
| plan20.yml | manual-only | 235.3 | - |
| plan21.yml | ok | 18.2 | 30.0 |
| plan22.yml | manual-only | 236.4 | - |
| plan23.yml | running | 5.4 | 3.0 |
| plan24.yml | failed | 13.9 | 30.0 |
| plan26.yml | manual-only | 69.8 | - |
| plan27.yml | running | 3.9 | - |
| plan28.yml | ok | 1.5 | 28.4 |
| plan29.yml | manual-only | 69.8 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 567.8 | - |
| probe19.yml | manual-only | 398.3 | - |
| probe22.yml | manual-only | 242.6 | - |
| probe27.yml | manual-only | 74.7 | - |
| tradebot-scan.yml | ok | 0.7 | 26.5 |
| tradebot-settle.yml | ok | 6.5 | 26.0 |
| trial-scan-backstop.yml | ok | 0.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T16:24:14Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-12T09:25:19Z | 7.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 239.3 | - |
| research/results | info | 2026-12-12T12:12:58Z | 4.2 | - |
| trial | ok | 2026-12-12T09:54:50Z | 6.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — workflow stale (no run for 7 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If the cron is correct, manually trigger a run to confirm it executes.

---

### 2. `plan24.yml` — latest run failed
**Likely cause:** Two issues in the log:
- **Artifact upload error:** `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'` — the `actions/upload-artifact` step uses a relative path with `..`, which GitHub Actions forbids.
- **Git push race:** The push was initially rejected because the remote had new commits; the subsequent rebase + push succeeded, but the job had already failed due to the upload error.

**Next step:** Fix the artifact path to be an absolute path or a path relative to the workspace root (e.g., `${{ github.workspace }}/../plan24_store` won’t work; use a path inside the workspace or set `working-directory` so the path is valid). Re‑run the workflow after the fix.

---

### 3. `research/data/plan19` — data stale (last commit 7 h ago, limit 3 h)
**Likely cause:** The job that commits fresh data (likely the same `plan19.yml` workflow) hasn’t run, so no new data was pushed.  
**Next step:** Once `plan19.yml` runs successfully (see #1), it should commit updated data and clear this staleness. Verify the workflow’s commit/push step targets `research/data/plan19`.

---

**Note:** All diagnostics are based on the GitHub Actions logs and JSON you provided. I cannot see your local PC; if the scheduled runs depend on a local trigger or self‑hosted runner, check that machine’s connectivity and runner status.
