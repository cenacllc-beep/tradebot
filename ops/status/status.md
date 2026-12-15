# Backup AI status

Generated 2026-12-15 19:44 La Paz (2026-12-15T23:44:18Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 5.6 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49481295628)
- research/data/plan19 last committed 5.6 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.3 | 3.0 |
| plan10.yml | manual-only | 766.0 | - |
| plan11.yml | manual-only | 321.9 | - |
| plan15.yml | manual-only | 646.0 | - |
| plan16.yml | manual-only | 636.4 | - |
| plan17.yml | manual-only | 636.4 | - |
| plan18.yml | manual-only | 616.7 | - |
| plan19.yml | stale | 11.1 | 3.0 |
| plan20.yml | manual-only | 314.6 | - |
| plan21.yml | ok | 24.8 | 30.0 |
| plan22.yml | manual-only | 315.8 | - |
| plan23.yml | running | 5.3 | 3.0 |
| plan24.yml | failed | 17.1 | 30.0 |
| plan26.yml | manual-only | 149.1 | - |
| plan27.yml | manual-only | 33.1 | - |
| plan28.yml | ok | 4.1 | 28.4 |
| plan29.yml | manual-only | 149.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 647.1 | - |
| probe19.yml | manual-only | 477.6 | - |
| probe22.yml | manual-only | 321.9 | - |
| probe27.yml | manual-only | 154.1 | - |
| tradebot-scan.yml | ok | 3.3 | 26.5 |
| tradebot-settle.yml | ok | 9.3 | 26.0 |
| trial-scan-backstop.yml | ok | 3.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T23:26:09Z | 0.3 | 6 |
| research/data/plan19 | stale | 2026-12-15T18:05:19Z | 5.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 318.6 | - |
| research/results | info | 2026-12-15T16:28:15Z | 7.3 | - |
| trial | ok | 2026-12-15T14:25:17Z | 9.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — 2026-12-15 23:44 UTC**

---

### 1. `plan19.yml` — stale (no run for 5.6 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire — possible runner queue backlog, a mis‑cron expression, or the workflow file was changed and not re‑registered.  
**Next step:** Check the workflow’s “Timing” tab in Actions to see if the cron schedule is still active; if it looks correct, manually dispatch a run to unblock the pipeline.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The artifact uploaded successfully (ID 16868829010), but seconds later the `verify-upload` step got a 404 “ArtifactGone”. This is a race condition: GitHub sometimes makes the artifact unavailable for a brief window after upload, or the artifact was auto‑cleaned by a retention policy.  
**Next step:** In `tools/plan24_persistence.py verify-upload`, add a short retry/backoff (e.g., 3× with 10 s sleep) before treating a 404 as fatal. Re‑run the workflow after the change.

---

### 3. `research/data/plan19` — stale (last commit 5.6 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commit was pushed.  
**Next step:** Fix problem #1; the data freshness will recover automatically on the next successful plan19 run.

---

**Note:** I cannot see your local PC. If the plan19 schedule relies on a self‑hosted runner that’s offline, that would also explain the stall — check the runner status in Settings → Actions → Runners.
