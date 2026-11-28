# Backup AI status

Generated 2026-11-28 08:14 La Paz (2026-11-28T12:14:37Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan19.yml: no run for 3.1 h (schedule allows 3.0 h)
- research/data/plan19 last committed 3.2 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.6 | 3.0 |
| plan10.yml | manual-only | 346.5 | - |
| plan11.yml | manual-only | 23.6 | - |
| plan15.yml | manual-only | 226.5 | - |
| plan16.yml | manual-only | 216.9 | - |
| plan17.yml | manual-only | 216.9 | - |
| plan18.yml | manual-only | 197.2 | - |
| plan19.yml | stale | 8.4 | 3.0 |
| plan20.yml | manual-only | 23.6 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 227.6 | - |
| probe19.yml | manual-only | 58.1 | - |
| probe22.yml | manual-only | 32.0 | - |
| tradebot-scan.yml | ok | 3.3 | 26.5 |
| tradebot-settle.yml | ok | 10.6 | 26.0 |
| trial-scan-backstop.yml | ok | 3.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-11-28T12:08:08Z | 0.1 | 6 |
| research/data/plan19 | stale | 2026-11-28T09:05:26Z | 3.2 | 3 |
| research/data/plan20 | info | 2026-11-27T17:39:58Z | 18.6 | - |
| research/results | info | 2026-11-27T17:39:58Z | 18.6 | - |
| trial | ok | 2026-11-28T01:43:13Z | 10.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – 2026-11-28 12:14 UTC**

**1. Workflow `plan19.yml` – stale (no run for 3.1 h, schedule allows 3.0 h)**  
*Likely cause:* The scheduled trigger either didn’t fire (GitHub Actions scheduler can drift a few minutes) or the workflow started but failed before logging a run.  
*Next step:* Open the Actions tab for `plan19.yml` and check the “Workflow runs” list for any recent attempt (even a failed one). If none appears, manually trigger the workflow once to verify it runs, then watch the next scheduled window.

**2. Data feed `research/data/plan19` – stale (last commit 3.2 h ago, limit 3 h)**  
*Likely cause:* The job that commits fresh data either didn’t run (see workflow above) or ran but didn’t push a commit. Since the data is pushed from your local machine, the delay could also be on your PC (e.g., script not executed, network issue).  
*Next step:* Confirm the data‑generation script ran locally in the last 3 h and that `git push` succeeded. If the script is tied to the `plan19.yml` workflow, fixing the workflow run (step 1) should restore the data commits automatically.
