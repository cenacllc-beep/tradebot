# Backup AI status

Generated 2026-12-01 02:02 La Paz (2026-12-01T06:02:51Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- tradebot-settle.yml: no run for 29.3 h (schedule allows 26.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.2 | 3.0 |
| plan10.yml | manual-only | 412.3 | - |
| plan11.yml | manual-only | 89.4 | - |
| plan15.yml | manual-only | 292.3 | - |
| plan16.yml | manual-only | 282.7 | - |
| plan17.yml | manual-only | 282.7 | - |
| plan18.yml | manual-only | 263.1 | - |
| plan19.yml | running | 4.2 | 3.0 |
| plan20.yml | manual-only | 89.4 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 293.4 | - |
| probe19.yml | manual-only | 123.9 | - |
| probe22.yml | manual-only | 97.8 | - |
| tradebot-scan.yml | ok | 14.2 | 26.5 |
| tradebot-settle.yml | stale | 29.3 | 26.0 |
| trial-scan-backstop.yml | ok | 14.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-01T05:52:22Z | 0.2 | 6 |
| research/data/plan19 | ok | 2026-12-01T05:25:19Z | 0.6 | 3 |
| research/data/plan20 | info | 2026-11-27T17:39:58Z | 84.4 | - |
| research/results | info | 2026-11-27T17:39:58Z | 84.4 | - |
| trial | ok | 2026-11-30T00:58:32Z | 29.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report**

**tradebot-settle.yml** – stale (no run for 29.3 h, schedule expects one every 26 h)

**Likely cause:** The scheduled trigger didn't fire. Common reasons are a temporary GitHub Actions scheduler delay, a recent edit to the workflow file that hasn't been pushed (so the schedule isn't registered), or the workflow being disabled in the UI.

**Suggested next step:** Open the workflow in the GitHub Actions tab, confirm it's enabled, and use "Run workflow" to trigger it manually. If it runs successfully, the schedule should resume on its own. If it fails, check the run log for errors. (Your PC isn't visible from here, so any local changes to the workflow file would need to be pushed to GitHub first.)
