# Backup AI status

Generated 2026-12-16 14:52 La Paz (2026-12-16T18:52:28Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan23.yml: no run for 6.5 h (schedule allows 3.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.9 | 3.0 |
| plan10.yml | manual-only | 785.1 | - |
| plan11.yml | manual-only | 341.0 | - |
| plan15.yml | manual-only | 665.1 | - |
| plan16.yml | manual-only | 655.6 | - |
| plan17.yml | manual-only | 655.5 | - |
| plan18.yml | manual-only | 635.9 | - |
| plan19.yml | running | 1.0 | 3.0 |
| plan20.yml | manual-only | 333.8 | - |
| plan21.yml | ok | 2.7 | 30.0 |
| plan22.yml | manual-only | 334.9 | - |
| plan23.yml | stale | 6.5 | 3.0 |
| plan24.yml | ok | 14.5 | 30.0 |
| plan26.yml | manual-only | 168.3 | - |
| plan27.yml | running | 0.5 | - |
| plan28.yml | ok | 7.1 | 28.4 |
| plan29.yml | manual-only | 168.2 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 666.3 | - |
| probe19.yml | manual-only | 496.8 | - |
| probe22.yml | manual-only | 341.1 | - |
| probe27.yml | manual-only | 173.2 | - |
| tradebot-scan.yml | ok | 3.4 | 26.5 |
| tradebot-settle.yml | ok | 10.1 | 26.0 |
| trial-scan-backstop.yml | ok | 3.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-16T18:52:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-16T18:05:22Z | 0.8 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 337.8 | - |
| research/results | info | 2026-12-16T17:16:33Z | 1.6 | - |
| trial | ok | 2026-12-16T08:49:19Z | 10.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

**Problem:** `plan23.yml` has not run for 6.5 hours; its schedule expects a run at least every 3 hours.

**Likely cause:** The scheduled workflow did not trigger. Common reasons are a cron syntax error in the workflow file, GitHub pausing scheduled runs after 60 days of repository inactivity, or a temporary GitHub Actions scheduler delay.

**Suggested next step:** Open the workflow file and verify the `on.schedule.cron` expression. Then manually trigger a run (Actions → plan23.yml → Run workflow) to confirm it executes. If it runs manually, the schedule syntax is likely correct and the issue was a scheduler hiccup or inactivity pause.

**Note:** Your PC is not visible from here. If `plan23.yml` uses a self-hosted runner on your machine, check that the runner service is online and idle.
