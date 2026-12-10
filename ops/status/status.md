# Backup AI status

Generated 2026-12-10 13:41 La Paz (2026-12-10T17:41:06Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 8.2 h (schedule allows 3.0 h)
- plan23.yml: no run for 8.1 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)
- research/data/plan19 last committed 8.3 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.0 | 3.0 |
| plan10.yml | manual-only | 639.9 | - |
| plan11.yml | manual-only | 195.8 | - |
| plan15.yml | manual-only | 520.0 | - |
| plan16.yml | manual-only | 510.4 | - |
| plan17.yml | manual-only | 510.4 | - |
| plan18.yml | manual-only | 490.7 | - |
| plan19.yml | stale | 13.6 | 3.0 |
| plan20.yml | manual-only | 188.6 | - |
| plan21.yml | ok | 22.5 | 30.0 |
| plan22.yml | manual-only | 189.7 | - |
| plan23.yml | stale | 8.1 | 3.0 |
| plan24.yml | failed | 17.6 | 30.0 |
| plan26.yml | manual-only | 23.1 | - |
| plan27.yml | running | 2.4 | - |
| plan28.yml | ok | 3.1 | 28.4 |
| plan29.yml | manual-only | 23.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 521.1 | - |
| probe19.yml | manual-only | 351.6 | - |
| probe22.yml | manual-only | 195.9 | - |
| probe27.yml | manual-only | 28.0 | - |
| tradebot-scan.yml | ok | 2.2 | 26.5 |
| tradebot-settle.yml | ok | 9.8 | 26.0 |
| trial-scan-backstop.yml | ok | 2.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T17:40:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-10T09:25:22Z | 8.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 192.6 | - |
| research/results | info | 2026-12-10T14:04:51Z | 3.6 | - |
| trial | ok | 2026-12-10T07:54:13Z | 9.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems (2026-12-10)**

---

### 1. `plan19.yml` — stale (no run for 8.2 h, schedule 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s “Runs” tab for any recent queued/failed runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan23.yml` — stale (no run for 8.1 h, schedule 3 h)
**Likely cause:** Same class of issue as plan19 — scheduler or runner didn’t start the job.  
**Next step:** Same as above: inspect recent runs, then manually trigger to confirm the workflow executes.

---

### 3. `plan24.yml` — failed (run 48436742979)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which GitHub Actions no longer permits. The subsequent git push/rebase succeeded, but the job fails on the artifact upload.  
**Next step:** Edit the workflow (or the step that sets `PLAN24_STORE`) to use an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` is still `..`; move the store inside the workspace or use a symlink created in a prior step).

---

### 4. `research/data/plan19` — stale (last commit 8.3 h ago, limit 3 h)
**Likely cause:** The plan19 workflow (which should commit fresh data) hasn’t run, so no new commits land in this data directory.  
**Next step:** Fix the plan19 workflow (see #1); once it runs and commits, this data feed will update automatically. If the workflow runs but data still doesn’t commit, check the workflow’s commit/push logic for plan19.

---

**Note:** All issues are on GitHub-hosted runners; nothing here indicates a problem on your local PC.
