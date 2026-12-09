# Backup AI status

Generated 2026-12-09 18:16 La Paz (2026-12-09T22:16:47Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 4.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)
- research/data/plan19 last committed 4.2 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.0 | 3.0 |
| plan10.yml | manual-only | 620.5 | - |
| plan11.yml | manual-only | 176.4 | - |
| plan15.yml | manual-only | 500.6 | - |
| plan16.yml | manual-only | 491.0 | - |
| plan17.yml | manual-only | 490.9 | - |
| plan18.yml | manual-only | 471.3 | - |
| plan19.yml | stale | 9.6 | 3.0 |
| plan20.yml | manual-only | 169.2 | - |
| plan21.yml | ok | 3.1 | 30.0 |
| plan22.yml | manual-only | 170.3 | - |
| plan23.yml | running | 1.4 | 3.0 |
| plan24.yml | failed | 24.9 | 30.0 |
| plan26.yml | manual-only | 3.7 | - |
| plan27.yml | running | 3.7 | - |
| plan28.yml | ok | 7.7 | 28.4 |
| plan29.yml | manual-only | 3.6 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 501.7 | - |
| probe19.yml | manual-only | 332.1 | - |
| probe22.yml | manual-only | 176.5 | - |
| probe27.yml | manual-only | 8.6 | - |
| tradebot-scan.yml | ok | 4.2 | 26.5 |
| tradebot-settle.yml | ok | 18.3 | 26.0 |
| trial-scan-backstop.yml | ok | 4.5 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-09T22:16:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-09T18:05:23Z | 4.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 173.2 | - |
| research/results | info | 2026-12-09T18:39:07Z | 3.6 | - |
| trial | ok | 2026-12-09T03:59:25Z | 18.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — workflow stale (no run for 4.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled by a prior failure).  
**Next step:** Check the workflow’s “Runs” tab for any recent queued/failed runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan24.yml` — latest run failed
**Likely cause:** The `actions/upload-artifact` step received an invalid path (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects patterns containing `..`. The subsequent git commit/push/retry succeeded, but the job failed because the artifact upload step errored.  
**Next step:** Fix the `path` input in the upload-artifact step to use an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use a symlink).

---

### 3. `research/data/plan19` — data feed stale (last commit 4.2 h ago, limit 3 h)
**Likely cause:** The upstream job that writes to `research/data/plan19` hasn’t run or hasn’t committed (could be the same root cause as #1, or a separate data‑fetch job that’s stuck).  
**Next step:** Inspect the workflow that updates `research/data/plan19` (likely `plan19.yml` or a dedicated data job) — re‑run it manually and confirm it commits within the 3‑hour window.

---

**Note:** I cannot see your local PC; if any of these workflows depend on a local runner or a manual step run from your machine, that could also explain the staleness.
