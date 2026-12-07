# Backup AI status

Generated 2026-12-07 03:31 La Paz (2026-12-07T07:31:28Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 78.5 h (schedule allows 30.0 h)
- plan23.yml: no run for 8.2 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.7 | 3.0 |
| plan10.yml | manual-only | 557.8 | - |
| plan11.yml | manual-only | 113.7 | - |
| plan15.yml | manual-only | 437.8 | - |
| plan16.yml | manual-only | 428.2 | - |
| plan17.yml | manual-only | 428.2 | - |
| plan18.yml | manual-only | 408.5 | - |
| plan19.yml | ok | 5.7 | 3.0 |
| plan20.yml | manual-only | 106.4 | - |
| plan21.yml | stale | 78.6 | 30.0 |
| plan22.yml | manual-only | 107.5 | - |
| plan23.yml | stale | 8.2 | 3.0 |
| plan24.yml | failed | 13.6 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 438.9 | - |
| probe19.yml | manual-only | 269.4 | - |
| probe22.yml | manual-only | 113.7 | - |
| tradebot-scan.yml | ok | 6.6 | 26.5 |
| tradebot-settle.yml | ok | 6.9 | 26.0 |
| trial-scan-backstop.yml | ok | 6.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T07:31:20Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-07T07:05:20Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 110.4 | - |
| research/results | info | 2026-12-03T14:59:39Z | 88.5 | - |
| trial | ok | 2026-12-07T00:58:50Z | 6.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Jobs**

---

### 1. `plan21.yml` — stale (no run for 78.5 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger (cron) either isn’t firing or the workflow was disabled/removed from the schedule.  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify it’s still present in the repo; then manually trigger a run from the Actions UI to confirm it executes.

---

### 2. `plan23.yml` — stale (no run for 8.2 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — cron not firing or workflow disabled.  
**Next step:** Inspect `plan23.yml`’s schedule block and run a manual dispatch to verify the workflow still works.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** `http.client.IncompleteRead` while fetching METAR data from the IEM service (`plan11.py:395`). The remote server closed the connection before sending the full response body (47,956 bytes read, more expected). This is a transient network/upstream issue, not a code bug.  
**Next step:** Re-run the workflow (manual dispatch). If it fails again, add a retry/backoff around the IEM HTTP call in `plan11.py` (outside frozen files this would be the fix, but per rules I cannot suggest editing `plan11.py`; a human must decide whether to patch the research helper).

---

**Note:** The artifact upload step also failed because the path `../plan24_store` uses `..`, which GitHub Actions no longer allows. That’s a secondary issue that will surface on the next successful run.

**PC visibility:** I cannot see your local machine; if the cron schedules rely on a self-hosted runner that’s offline, that would also explain the staleness.
