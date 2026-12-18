# Backup AI status

Generated 2026-12-18 05:13 La Paz (2026-12-18T09:13:57Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan19.yml: no run for 7.1 h (schedule allows 3.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.5 | 3.0 |
| plan10.yml | manual-only | 823.5 | - |
| plan11.yml | manual-only | 379.4 | - |
| plan15.yml | manual-only | 703.5 | - |
| plan16.yml | manual-only | 693.9 | - |
| plan17.yml | manual-only | 693.9 | - |
| plan18.yml | manual-only | 674.2 | - |
| plan19.yml | stale | 7.1 | 3.0 |
| plan20.yml | manual-only | 372.1 | - |
| plan21.yml | ok | 21.4 | 30.0 |
| plan22.yml | manual-only | 373.2 | - |
| plan23.yml | running | 2.7 | 3.0 |
| plan24.yml | ok | 17.4 | 30.0 |
| plan26.yml | manual-only | 206.6 | - |
| plan27.yml | manual-only | 23.8 | - |
| plan28.yml | ok | 3.6 | 28.4 |
| plan29.yml | manual-only | 206.6 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 704.6 | - |
| probe19.yml | manual-only | 535.1 | - |
| probe22.yml | manual-only | 379.4 | - |
| probe27.yml | manual-only | 211.5 | - |
| tradebot-scan.yml | ok | 2.5 | 26.5 |
| tradebot-settle.yml | ok | 7.5 | 26.0 |
| trial-scan-backstop.yml | ok | 2.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-18T09:13:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-18T09:05:29Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 376.1 | - |
| research/results | info | 2026-12-18T01:56:20Z | 7.3 | - |
| trial | ok | 2026-12-18T01:44:56Z | 7.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – GitHub Actions**

**Problem:** `plan19.yml` – no run for 7.1 h (schedule allows 3.0 h)  
**Likely cause:** The scheduled trigger did not fire. Common reasons are a mis‑written cron expression in the workflow file, a temporary GitHub Actions scheduler delay, or the workflow being disabled/overridden in the repository settings.  
**Suggested next step:** Open `plan19.yml` and verify the `on.schedule.cron` value is correct. Then check the GitHub Actions “Workflows” page to see if the workflow is enabled and manually trigger a run (using “Run workflow”) to confirm it executes. If it runs manually, the issue is likely the scheduler; monitor GitHub’s status page for any ongoing incidents.  

*No other problems were reported. The user’s local PC is not involved in this scheduled GitHub Actions run.*
