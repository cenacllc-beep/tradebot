# Backup AI status

Generated 2026-12-05 01:59 La Paz (2026-12-05T05:59:36Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 5.1 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.2 | 3.0 |
| plan10.yml | manual-only | 508.2 | - |
| plan11.yml | manual-only | 64.1 | - |
| plan15.yml | manual-only | 388.3 | - |
| plan16.yml | manual-only | 378.7 | - |
| plan17.yml | manual-only | 378.7 | - |
| plan18.yml | manual-only | 359.0 | - |
| plan19.yml | running | 4.2 | 3.0 |
| plan20.yml | manual-only | 56.9 | - |
| plan21.yml | ok | 29.0 | 30.0 |
| plan22.yml | manual-only | 58.0 | - |
| plan23.yml | stale | 5.1 | 3.0 |
| plan24.yml | failed | 12.0 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 389.4 | - |
| probe19.yml | manual-only | 219.9 | - |
| probe22.yml | manual-only | 64.2 | - |
| tradebot-scan.yml | ok | 4.6 | 26.5 |
| tradebot-settle.yml | ok | 4.6 | 26.0 |
| trial-scan-backstop.yml | ok | 4.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T05:59:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-05T05:25:20Z | 0.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 60.9 | - |
| research/results | info | 2026-12-03T14:59:39Z | 39.0 | - |
| trial | ok | 2026-12-05T01:23:51Z | 4.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions (2026-12-05 05:59 UTC)**

---

### 1. `plan23.yml` — **stale** (no run for 5.1 h; schedule expects ≤ 3 h)

**Likely cause**  
The scheduled trigger didn’t fire. Common reasons:  
- Workflow file has `on.schedule` but the cron expression is wrong or the workflow is disabled in the UI.  
- Concurrency group limits (e.g., another run stuck in “queued”).  
- GitHub Actions service delay (rare, but possible).

**Suggested next step**  
Open the Actions tab → `plan23.yml` → check “Workflow runs” for any queued/pending runs. Verify the cron syntax in the YAML and that the workflow isn’t disabled. If nothing is queued, manually trigger a run (workflow_dispatch) to confirm it executes.

---

### 2. `plan24.yml` — **failed** (run 47392879220)

**Likely cause**  
The **artifact upload step** fails with:  
```
##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The path uses `..` which the `actions/upload-artifact` action rejects. The subsequent git commit/push succeeds (rebase + push), but the job fails because the upload step errored.

**Suggested next step**  
Edit `plan24.yml` (or the composite action it calls) and change the artifact `path` to an absolute path or a relative path **without** `..`. For example, use `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or copy the store into the workspace first. Re-run the workflow after the fix.

---

**Note** — I cannot see your local PC; if `plan23.yml`’s schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
