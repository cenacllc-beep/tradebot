# Backup AI status

Generated 2026-12-07 19:13 La Paz (2026-12-07T23:13:42Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 6.5 h (schedule allows 3.0 h)
- plan21.yml: no run for 94.2 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)
- research/data/plan19 last committed 6.8 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.2 | 3.0 |
| plan10.yml | manual-only | 573.5 | - |
| plan11.yml | manual-only | 129.4 | - |
| plan15.yml | manual-only | 453.5 | - |
| plan16.yml | manual-only | 443.9 | - |
| plan17.yml | manual-only | 443.9 | - |
| plan18.yml | manual-only | 424.2 | - |
| plan19.yml | stale | 11.8 | 3.0 |
| plan20.yml | manual-only | 122.1 | - |
| plan21.yml | stale | 94.3 | 30.0 |
| plan22.yml | manual-only | 123.2 | - |
| plan23.yml | ok | 1.4 | 3.0 |
| plan24.yml | failed | 0.3 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 454.6 | - |
| probe19.yml | manual-only | 285.1 | - |
| probe22.yml | manual-only | 129.4 | - |
| tradebot-scan.yml | ok | 7.5 | 26.5 |
| tradebot-settle.yml | ok | 22.6 | 26.0 |
| trial-scan-backstop.yml | ok | 8.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T22:58:08Z | 0.3 | 6 |
| research/data/plan19 | stale | 2026-12-07T16:25:23Z | 6.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 126.1 | - |
| research/results | info | 2026-12-03T14:59:39Z | 104.2 | - |
| trial | ok | 2026-12-07T00:58:50Z | 22.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 6.5 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire, or the workflow was disabled/paused.  
**Next step:** Check the workflow’s “Runs” tab on GitHub — see if it’s queued, disabled, or hitting a concurrency limit. If it’s a cron schedule, verify the cron expression and timezone in the YAML.

---

### 2. `plan21.yml` — stale (no run for 94.2 h, schedule allows 30 h)
**Likely cause:** Same class of issue as plan19 — scheduled trigger not firing. The longer gap suggests it may have been missed for multiple cycles.  
**Next step:** Same as above — open the workflow on GitHub, confirm it’s enabled, and check recent workflow-run history for any pattern (e.g., only runs on weekdays).

---

### 3. `plan24.yml` — failed (run 47681821793)
**Likely cause:** Network-level `http.client.IncompleteRead` while fetching METAR data from the IEM service (`plan11.py:http_iem`). The remote server closed the connection before sending the full response. This is a transient upstream/network issue, not a code bug.  
**Next step:** Re-run the workflow manually from the Actions UI. If it fails again, add a retry/backoff around the `get_bytes` call in `plan11.py` (but that file is research code — you’d need a human to approve any change).

---

### 4. `research/data/plan19` — stale (last commit 6.8 h ago, limit 3 h)
**Likely cause:** The job that writes to this data path (likely plan19.yml) hasn’t run, so no new commit was pushed.  
**Next step:** Fix the plan19.yml stale run (item 1). Once that workflow runs and commits, this data freshness will recover automatically.

---

**Note:** The artifact-upload error in the plan24 log (`Relative pathing '.' and '..' is not allowed`) is a side effect of the earlier failure — it won’t block the next successful run. No action needed there.

**PC-side issues:** None of these problems indicate an issue on your local machine; all are GitHub Actions scheduling or upstream network behavior.
