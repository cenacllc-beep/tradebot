# Backup AI status

Generated 2026-12-13 23:37 La Paz (2026-12-14T03:37:24Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 10.1 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.8 | 3.0 |
| plan10.yml | manual-only | 721.9 | - |
| plan11.yml | manual-only | 277.8 | - |
| plan15.yml | manual-only | 601.9 | - |
| plan16.yml | manual-only | 592.3 | - |
| plan17.yml | manual-only | 592.3 | - |
| plan18.yml | manual-only | 572.6 | - |
| plan19.yml | running | 2.8 | 3.0 |
| plan20.yml | manual-only | 270.5 | - |
| plan21.yml | ok | 7.5 | 30.0 |
| plan22.yml | manual-only | 271.6 | - |
| plan23.yml | stale | 10.1 | 3.0 |
| plan24.yml | failed | 2.7 | 30.0 |
| plan26.yml | manual-only | 105.0 | - |
| plan27.yml | running | 4.0 | - |
| plan28.yml | ok | 14.0 | 28.4 |
| plan29.yml | manual-only | 105.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 603.0 | - |
| probe19.yml | manual-only | 433.5 | - |
| probe22.yml | manual-only | 277.8 | - |
| probe27.yml | manual-only | 109.9 | - |
| tradebot-scan.yml | ok | 8.3 | 26.5 |
| tradebot-settle.yml | ok | 19.9 | 26.0 |
| trial-scan-backstop.yml | ok | 8.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T03:36:18Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-14T03:25:19Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 274.5 | - |
| research/results | info | 2026-12-13T22:22:27Z | 5.2 | - |
| trial | ok | 2026-12-13T07:44:12Z | 19.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions (2026-12-14T03:37Z)**

---

### 1. `plan23.yml` — **stale** (no run for 10.1 h, schedule expects ≤3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons:  
- Workflow file has a syntax error or invalid cron expression.  
- Concurrency/group limits are blocking new runs.  
- The repository’s Actions minutes/quota are exhausted (unlikely for a small project).  
- The workflow was manually disabled or the `on.schedule` block was removed.

**Next step**  
Open the workflow file (`.github/workflows/plan23.yml`) and verify the `on.schedule` cron line is present and valid. Then check the **Actions → plan23** page for any “queued” or “waiting” runs. If nothing is queued, manually trigger a run (Run workflow button) to confirm the scheduler works.

---

### 2. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)
**Likely cause**  
The job failed at the **upload-artifact** step:
```
##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The artifact path uses `..`, which GitHub Actions no longer accepts. The subsequent git push/retry succeeded, but the job status stays “failed” because the artifact upload step errored.

**Next step**  
Edit `.github/workflows/plan24.yml` and change the `path:` input of the `actions/upload-artifact` step to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace). Do **not** use `..`. Re-run the workflow.

---

**Note** — I cannot see your local PC. If `plan23.yml`’s scheduler works when manually triggered but still doesn’t run on cron, the issue is server-side (GitHub Actions scheduler). If the manual trigger also fails, the problem is in the workflow file itself.
