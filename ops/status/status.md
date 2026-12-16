# Backup AI status

Generated 2026-12-16 07:54 La Paz (2026-12-16T11:54:36Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan28.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49769446521)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.0 | 3.0 |
| plan10.yml | manual-only | 778.1 | - |
| plan11.yml | manual-only | 334.1 | - |
| plan15.yml | manual-only | 658.2 | - |
| plan16.yml | manual-only | 648.6 | - |
| plan17.yml | manual-only | 648.6 | - |
| plan18.yml | manual-only | 628.9 | - |
| plan19.yml | ok | 5.4 | 3.0 |
| plan20.yml | manual-only | 326.8 | - |
| plan21.yml | ok | 10.5 | 30.0 |
| plan22.yml | manual-only | 327.9 | - |
| plan23.yml | running | 0.5 | 3.0 |
| plan24.yml | ok | 7.6 | 30.0 |
| plan26.yml | manual-only | 161.3 | - |
| plan27.yml | running | 3.6 | - |
| plan28.yml | failed | 0.1 | 28.4 |
| plan29.yml | manual-only | 161.3 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 659.3 | - |
| probe19.yml | manual-only | 489.8 | - |
| probe22.yml | manual-only | 334.1 | - |
| probe27.yml | manual-only | 166.2 | - |
| tradebot-scan.yml | ok | 10.9 | 26.5 |
| tradebot-settle.yml | ok | 3.1 | 26.0 |
| trial-scan-backstop.yml | ok | 3.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-16T11:54:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-16T11:25:19Z | 0.5 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 330.8 | - |
| research/results | info | 2026-12-15T16:28:15Z | 19.4 | - |
| trial | ok | 2026-12-16T08:49:19Z | 3.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions (plan28.yml)**  

**Problem**  
The `collect` job in `plan28.yml` failed with exit code 1. The log shows the Python script `research/plan28.py collect` attempted to download ECMWF forecast data for three dates:  
- **2026-12-16 (today)**: 404 Not Found — data not yet published.  
- **2026-12-15 (yesterday)**: 401 Unauthorized — authentication failed.  
- **2026-12-14, 2026-12-13**: already stored locally.  

Because the script aborted on the 401, no JSON output files were produced, so the artifact upload step found nothing to upload.

**Likely Cause**  
The ECMWF API returned **401 Unauthorized** for the most recent completed day (2026-12-15). This usually means the API key/[REDACTED] in GitHub Secrets has expired, been revoked, or lacks permission for the requested dataset. Today’s data (2026-12-16) is genuinely not ready yet (404), but the script treats any error as fatal.

**Suggested Next Step**  
Check the ECMWF credentials in the repository’s **GitHub Actions secrets** (Settings → Secrets and variables → Actions). Verify the API key is current and has access to the `ifs/0p25/enfo` dataset. If the key is valid, the issue may be on ECMWF’s side (temporary outage or policy change) — in that case, re-run the workflow later.  

*Note: The failing script lives under `research/`, which is frozen per project rules. Any code change to handle missing/partial data would require a policy exception.*
