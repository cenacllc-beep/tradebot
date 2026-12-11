# Backup AI status

Generated 2026-12-11 05:06 La Paz (2026-12-11T09:06:36Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 8.3 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48699767250)
- research/data/plan19 last committed 8.7 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.0 | 3.0 |
| plan10.yml | manual-only | 655.3 | - |
| plan11.yml | manual-only | 211.2 | - |
| plan15.yml | manual-only | 535.4 | - |
| plan16.yml | manual-only | 525.8 | - |
| plan17.yml | manual-only | 525.8 | - |
| plan18.yml | manual-only | 506.1 | - |
| plan19.yml | stale | 13.5 | 3.0 |
| plan20.yml | manual-only | 204.0 | - |
| plan21.yml | ok | 12.0 | 30.0 |
| plan22.yml | manual-only | 205.1 | - |
| plan23.yml | running | 5.7 | 3.0 |
| plan24.yml | failed | 6.5 | 30.0 |
| plan26.yml | manual-only | 38.5 | - |
| plan27.yml | running | 2.8 | - |
| plan28.yml | ok | 18.5 | 28.4 |
| plan29.yml | manual-only | 38.5 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 536.5 | - |
| probe19.yml | manual-only | 367.0 | - |
| probe22.yml | manual-only | 211.3 | - |
| probe27.yml | manual-only | 43.4 | - |
| tradebot-scan.yml | ok | 13.2 | 26.5 |
| tradebot-settle.yml | ok | 25.2 | 26.0 |
| trial-scan-backstop.yml | ok | 13.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-11T09:06:13Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-11T00:25:19Z | 8.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 208.0 | - |
| research/results | info | 2026-12-11T05:42:01Z | 3.4 | - |
| trial | ok | 2026-12-10T07:54:13Z | 25.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 8.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backlog).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two errors in the log:
- **Artifact upload:** `actions/upload-artifact` rejects the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push rejection:** Remote had new commits; the retry logic rebased and pushed successfully, but the job still failed due to the artifact error.  
**Next step:** Fix the artifact path to be a relative path without `..` (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path). Re‑run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 8.7 h ago, limit 3 h)
**Likely cause:** Directly tied to problem #1 — the plan19 workflow hasn’t run, so no new data commits.  
**Next step:** Resolve problem #1; the data freshness will recover automatically once plan19 runs on schedule.

---

**Note:** I cannot see your local PC. If the plan19 schedule depends on a local trigger (e.g., a machine that must be online), verify that machine is running and authenticated.
