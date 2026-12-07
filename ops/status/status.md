# Backup AI status

Generated 2026-12-07 00:01 La Paz (2026-12-07T04:01:24Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 75.0 h (schedule allows 30.0 h)
- plan23.yml: no run for 4.7 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.2 | 3.0 |
| plan10.yml | manual-only | 554.2 | - |
| plan11.yml | manual-only | 110.2 | - |
| plan15.yml | manual-only | 434.3 | - |
| plan16.yml | manual-only | 424.7 | - |
| plan17.yml | manual-only | 424.7 | - |
| plan18.yml | manual-only | 405.0 | - |
| plan19.yml | running | 2.2 | 3.0 |
| plan20.yml | manual-only | 102.9 | - |
| plan21.yml | stale | 75.1 | 30.0 |
| plan22.yml | manual-only | 104.0 | - |
| plan23.yml | stale | 4.7 | 3.0 |
| plan24.yml | failed | 10.1 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 435.4 | - |
| probe19.yml | manual-only | 265.9 | - |
| probe22.yml | manual-only | 110.2 | - |
| tradebot-scan.yml | ok | 3.1 | 26.5 |
| tradebot-settle.yml | ok | 3.4 | 26.0 |
| trial-scan-backstop.yml | ok | 3.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T04:00:57Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-07T03:45:02Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 106.9 | - |
| research/results | info | 2026-12-03T14:59:39Z | 85.0 | - |
| trial | ok | 2026-12-07T00:58:50Z | 3.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-07**

| Workflow | State | Problem | Likely Cause | Suggested Next Step |
|----------|-------|---------|--------------|---------------------|
| plan21.yml | stale | No run for 75 h (schedule allows 30 h) | Scheduled trigger didn’t fire (GitHub Actions cron can be delayed or skipped if the repo has no recent activity). | Check the workflow’s `on.schedule` cron expression; manually trigger a run from the Actions UI to verify it still works. |
| plan23.yml | stale | No run for 4.7 h (schedule allows 3 h) | Same as above — scheduled trigger missed its window. | Same as plan21: verify cron and manually trigger once. |
| plan24.yml | failed | Latest run failed with `http.client.IncompleteRead` from IEM METAR fetch | Transient network/partial response from the external Iowa Environmental Mesonet service (not a code bug). | Re-run the workflow (it will retry the download). If it fails again, add a retry/backoff around the IEM call in `research/plan11.py` (but do not change frozen research code without review). |

**Notes**
- The plan24 failure is an external-service hiccup; the artifact upload step also warned about a relative path (`../plan24_store`), but that didn’t cause the failure.
- No other workflows or data feeds show problems.
- I cannot see your local PC; if the stale workflows are also meant to run locally, check your local scheduler separately.
