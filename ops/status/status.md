# Backup AI status

Generated 2026-12-16 06:24 La Paz (2026-12-16T10:24:30Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 9.3 h (schedule allows 3.0 h)
- plan28.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49769446521)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.9 | 3.0 |
| plan10.yml | manual-only | 776.6 | - |
| plan11.yml | manual-only | 332.6 | - |
| plan15.yml | manual-only | 656.7 | - |
| plan16.yml | manual-only | 647.1 | - |
| plan17.yml | manual-only | 647.1 | - |
| plan18.yml | manual-only | 627.4 | - |
| plan19.yml | running | 3.9 | 3.0 |
| plan20.yml | manual-only | 325.3 | - |
| plan21.yml | ok | 9.0 | 30.0 |
| plan22.yml | manual-only | 326.4 | - |
| plan23.yml | stale | 9.3 | 3.0 |
| plan24.yml | ok | 6.0 | 30.0 |
| plan26.yml | manual-only | 159.8 | - |
| plan27.yml | running | 2.1 | - |
| plan28.yml | failed | 0.5 | 28.4 |
| plan29.yml | manual-only | 159.8 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 657.8 | - |
| probe19.yml | manual-only | 488.3 | - |
| probe22.yml | manual-only | 332.6 | - |
| probe27.yml | manual-only | 164.7 | - |
| tradebot-scan.yml | ok | 9.4 | 26.5 |
| tradebot-settle.yml | ok | 1.6 | 26.0 |
| trial-scan-backstop.yml | ok | 1.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-16T10:24:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-16T10:05:23Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 329.3 | - |
| research/results | info | 2026-12-15T16:28:15Z | 17.9 | - |
| trial | ok | 2026-12-16T08:49:19Z | 1.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report**

**plan23.yml — stale (no run for 9.3 h, schedule expects ≤3 h)**
- **Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backlog).
- **Next step:** Check the workflow file’s `on.schedule` cron expression and ensure the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to verify the runner picks it up.

**plan28.yml — failed (latest run error)**
- **Likely cause:** The ECMWF data fetch returned **401 Unauthorized** for 2026‑12‑15 and **404 Not Found** for 2026‑12‑16 (the latter may simply not be published yet). The 401 suggests missing or expired API credentials for the ECMWF endpoint.
- **Next step:** Verify that the GitHub Actions [REDACTED] the ECMWF API key/token is present and valid. If the key rotated, update the secret. For the 404, confirm whether the 12z run for 2026‑12‑16 should already be available; if not, adjust the script to skip future dates gracefully.

*Note: I cannot see your local PC; if the ECMWF credentials are stored locally rather than in GitHub secrets, that would also explain the 401.*
