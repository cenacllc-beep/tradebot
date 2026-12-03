# Backup AI status

Generated 2026-12-03 14:33 La Paz (2026-12-03T18:33:40Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan23.yml: scheduled but has never run
- tradebot-settle.yml: no run for 27.2 h (schedule allows 26.0 h)
- research/data/live20 last committed 21.0 h ago (limit 6 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.0 | 3.0 |
| plan10.yml | manual-only | 472.8 | - |
| plan11.yml | manual-only | 28.7 | - |
| plan15.yml | manual-only | 352.8 | - |
| plan16.yml | manual-only | 343.2 | - |
| plan17.yml | manual-only | 343.2 | - |
| plan18.yml | manual-only | 323.6 | - |
| plan19.yml | running | 0.5 | 3.0 |
| plan20.yml | manual-only | 21.4 | - |
| plan21.yml | ok | 22.9 | 30.0 |
| plan22.yml | manual-only | 22.6 | - |
| plan23.yml | no-runs | - | 3.0 |
| plan24.yml | running | 3.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 353.9 | - |
| probe19.yml | manual-only | 184.4 | - |
| probe22.yml | manual-only | 28.8 | - |
| tradebot-scan.yml | ok | 14.6 | 26.5 |
| tradebot-settle.yml | stale | 27.2 | 26.0 |
| trial-scan-backstop.yml | ok | 14.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | stale | 2026-12-02T21:34:16Z | 21.0 | 6 |
| research/data/plan19 | ok | 2026-12-03T18:08:34Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 25.4 | - |
| research/results | info | 2026-12-03T14:59:39Z | 3.6 | - |
| trial | ok | 2026-12-03T01:03:38Z | 17.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions & Data Feeds**

1. **plan23.yml — scheduled but never run**  
   *Likely cause*: The cron schedule hasn’t fired yet, or the workflow file has a syntax error that prevents scheduling.  
   *Next step*: Open the workflow file, verify the `on.schedule.cron` expression, then use “Run workflow” manually to confirm it executes.

2. **tradebot-settle.yml — no run for 27.2 h (schedule allows 26 h)**  
   *Likely cause*: The last scheduled run failed or was skipped (quota exhaustion, missing permissions, or a silent error).  
   *Next step*: Check the workflow’s run history for the last attempt; look for red runs or “skipped” entries. Re-run the latest failed run manually to see the error.

3. **research/data/live20 — last commit 21 h ago (limit 6 h)**  
   *Likely cause*: The local process that pushes fresh data to this path (likely running on your PC) hasn’t executed in over 21 hours.  
   *Next step*: On your PC, verify the data-collection script/cron is still running and has network access to push commits. If it’s a GitHub Actions job, check that workflow for failures.
