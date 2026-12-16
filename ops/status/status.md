# Backup AI status

Generated 2026-12-15 23:25 La Paz (2026-12-16T03:25:51Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 9.3 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49481295628)
- research/data/plan19 last committed 9.3 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.5 | 3.0 |
| plan10.yml | manual-only | 769.7 | - |
| plan11.yml | manual-only | 325.6 | - |
| plan15.yml | manual-only | 649.7 | - |
| plan16.yml | manual-only | 640.1 | - |
| plan17.yml | manual-only | 640.1 | - |
| plan18.yml | manual-only | 620.4 | - |
| plan19.yml | stale | 14.8 | 3.0 |
| plan20.yml | manual-only | 318.3 | - |
| plan21.yml | ok | 2.0 | 30.0 |
| plan22.yml | manual-only | 319.4 | - |
| plan23.yml | running | 2.3 | 3.0 |
| plan24.yml | failed | 20.8 | 30.0 |
| plan26.yml | manual-only | 152.8 | - |
| plan27.yml | manual-only | 36.8 | - |
| plan28.yml | ok | 7.8 | 28.4 |
| plan29.yml | manual-only | 152.8 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 650.8 | - |
| probe19.yml | manual-only | 481.3 | - |
| probe22.yml | manual-only | 325.6 | - |
| probe27.yml | manual-only | 157.7 | - |
| tradebot-scan.yml | ok | 2.5 | 26.5 |
| tradebot-settle.yml | ok | 13.0 | 26.0 |
| trial-scan-backstop.yml | ok | 3.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-16T03:25:19Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-15T18:05:19Z | 9.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 322.3 | - |
| research/results | info | 2026-12-15T16:28:15Z | 11.0 | - |
| trial | ok | 2026-12-16T01:00:42Z | 2.4 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — 2026-12-16 03:25 UTC**

---

### 1. `plan19.yml` — stale (no run for 9.3 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions cron can be delayed or skipped under heavy load), or the workflow file has a syntax/permission issue that prevents it from queuing.  
**Next step:** Open the Actions tab, check “Workflow runs” for `plan19.yml` — if there’s no recent “Queued” entry, manually trigger a run (Run workflow → default branch) to confirm it still works. If it runs, the scheduler will resume on its own.

---

### 2. `plan24.yml` — failed (run 49481295628)
**Likely cause:** The artifact uploaded at 10:44:53 (ID 16868829010) returned **HTTP 404** seconds later when `verify-upload` tried to read it. GitHub sometimes makes a new artifact briefly invisible while it finalises replication across storage nodes.  
**Next step:** Re-run the failed workflow from the Actions UI (Re-run all jobs). The race usually clears on a fresh attempt. If it recurs, add a short `sleep 10` before the `verify-upload` step in the workflow YAML (this is a workflow-file change, not frozen code).

---

### 3. `research/data/plan19` — stale (last commit 9.3 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — the plan19 workflow hasn’t run, so no new data commit was pushed.  
**Next step:** Fix Problem 1; the data freshness will recover automatically on the next successful plan19 run.

---

**Note:** I cannot see your local PC. If the manual re-run of `plan24.yml` still fails with the same 404, the issue may be a GitHub-side artifact replication delay — in that case, wait a few minutes and retry, or contact GitHub Support if it persists.
