# Backup AI status

Generated 2026-12-07 04:52 La Paz (2026-12-07T08:52:55Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- live20.yml: no run for 7.0 h (schedule allows 3.0 h)
- plan21.yml: no run for 79.9 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 7.0 | 3.0 |
| plan10.yml | manual-only | 559.1 | - |
| plan11.yml | manual-only | 115.0 | - |
| plan15.yml | manual-only | 439.1 | - |
| plan16.yml | manual-only | 429.6 | - |
| plan17.yml | manual-only | 429.6 | - |
| plan18.yml | manual-only | 409.9 | - |
| plan19.yml | ok | 7.0 | 3.0 |
| plan20.yml | manual-only | 107.8 | - |
| plan21.yml | stale | 79.9 | 30.0 |
| plan22.yml | manual-only | 108.9 | - |
| plan23.yml | ok | 0.9 | 3.0 |
| plan24.yml | failed | 15.0 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 440.3 | - |
| probe19.yml | manual-only | 270.8 | - |
| probe22.yml | manual-only | 115.1 | - |
| tradebot-scan.yml | ok | 7.9 | 26.5 |
| tradebot-settle.yml | ok | 8.2 | 26.0 |
| trial-scan-backstop.yml | ok | 8.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T08:31:10Z | 0.4 | 6 |
| research/data/plan19 | ok | 2026-12-07T07:05:20Z | 1.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 111.8 | - |
| research/results | info | 2026-12-03T14:59:39Z | 89.9 | - |
| trial | ok | 2026-12-07T00:58:50Z | 7.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-07 08:52 UTC**

---

### 1. `live20.yml` — **stale** (no run for 7.0 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis-match, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to verify the runner picks it up.

---

### 2. `plan21.yml` — **stale** (no run for 79.9 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduled trigger not firing for an extended period.  
**Next step:** Inspect `plan21.yml`’s cron schedule and workflow enabled state. Manually run once to confirm the pipeline works; then monitor the next scheduled window.

---

### 3. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)
**Likely cause:** Network-level HTTP truncation while fetching METAR data from the IEM service (`http.client.IncompleteRead: 47956 bytes read`). The request started but the response stream closed early. This is a transient upstream / network issue, not a code bug.  
**Next step:** Re-run the workflow (it will retry the download). If it fails again, add a retry/backoff wrapper around the IEM fetch in `research/plan11.py` (outside frozen files) or increase the HTTP timeout. The artifact-upload path error (`..` not allowed) is a secondary symptom of the early failure — it will resolve once the main job succeeds.

---

**Note:** I cannot see your local PC; if the stale workflows are also triggered from a local machine (e.g., `act` or a self-hosted runner), check that machine’s connectivity and scheduler.
