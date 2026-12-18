# Backup AI status

Generated 2026-12-18 08:43 La Paz (2026-12-18T12:43:46Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan23.yml: no run for 6.2 h (schedule allows 3.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.3 | 3.0 |
| plan10.yml | manual-only | 827.0 | - |
| plan11.yml | manual-only | 382.9 | - |
| plan15.yml | manual-only | 707.0 | - |
| plan16.yml | manual-only | 697.4 | - |
| plan17.yml | manual-only | 697.4 | - |
| plan18.yml | manual-only | 677.7 | - |
| plan19.yml | running | 3.3 | 3.0 |
| plan20.yml | manual-only | 375.6 | - |
| plan21.yml | ok | 1.2 | 30.0 |
| plan22.yml | manual-only | 376.8 | - |
| plan23.yml | stale | 6.2 | 3.0 |
| plan24.yml | ok | 20.9 | 30.0 |
| plan26.yml | manual-only | 210.1 | - |
| plan27.yml | manual-only | 27.3 | - |
| plan28.yml | ok | 7.1 | 28.4 |
| plan29.yml | manual-only | 210.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 708.1 | - |
| probe19.yml | manual-only | 538.6 | - |
| probe22.yml | manual-only | 382.9 | - |
| probe27.yml | manual-only | 215.0 | - |
| tradebot-scan.yml | ok | 2.1 | 26.5 |
| tradebot-settle.yml | ok | 11.0 | 26.0 |
| trial-scan-backstop.yml | ok | 2.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-18T12:43:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-18T12:25:21Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 379.6 | - |
| research/results | info | 2026-12-18T01:56:20Z | 10.8 | - |
| trial | ok | 2026-12-18T01:44:56Z | 11.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – GitHub Actions**

**Problem:** `plan23.yml` – no run for 6.2 h (schedule allows 3.0 h)  
**Likely cause:** The scheduled trigger (cron) either didn’t fire or the workflow was paused/disabled, so the expected run was missed.  
**Suggested next step:** Open the workflow file, verify the cron expression is correct and the workflow is not disabled; then use “Run workflow” manually to confirm it executes.  

*Note: This is a GitHub-hosted workflow; the issue is not on your local PC.*
