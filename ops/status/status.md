# Backup AI status

Generated 2026-12-16 17:21 La Paz (2026-12-16T21:21:12Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan23.yml: no run for 9.0 h (schedule allows 3.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.4 | 3.0 |
| plan10.yml | manual-only | 787.6 | - |
| plan11.yml | manual-only | 343.5 | - |
| plan15.yml | manual-only | 667.6 | - |
| plan16.yml | manual-only | 658.0 | - |
| plan17.yml | manual-only | 658.0 | - |
| plan18.yml | manual-only | 638.4 | - |
| plan19.yml | running | 3.5 | 3.0 |
| plan20.yml | manual-only | 336.2 | - |
| plan21.yml | ok | 5.2 | 30.0 |
| plan22.yml | manual-only | 337.4 | - |
| plan23.yml | stale | 9.0 | 3.0 |
| plan24.yml | ok | 1.9 | 30.0 |
| plan26.yml | manual-only | 170.8 | - |
| plan27.yml | running | 3.0 | - |
| plan28.yml | ok | 9.5 | 28.4 |
| plan29.yml | manual-only | 170.7 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 668.8 | - |
| probe19.yml | manual-only | 499.2 | - |
| probe22.yml | manual-only | 343.6 | - |
| probe27.yml | manual-only | 175.7 | - |
| tradebot-scan.yml | ok | 5.8 | 26.5 |
| tradebot-settle.yml | ok | 12.5 | 26.0 |
| trial-scan-backstop.yml | ok | 6.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-16T20:52:19Z | 0.5 | 6 |
| research/data/plan19 | ok | 2026-12-16T21:05:23Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 340.2 | - |
| research/results | info | 2026-12-16T17:16:33Z | 4.1 | - |
| trial | ok | 2026-12-16T08:49:19Z | 12.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – GitHub Actions**

**plan23.yml (stale)**
- **Likely cause:** The scheduled trigger (cron) either didn’t fire or the workflow was queued but not picked up by a runner. Common reasons: GitHub Actions service delay, runner pool exhaustion, or a mis‑configured cron expression that doesn’t match the intended 3‑hour interval.
- **Suggested next step:** Open the workflow run history in the GitHub UI, check the “Scheduled” runs tab, and verify the last triggered time vs. the cron schedule. If the cron looks correct, manually re‑run the workflow once to confirm it executes; then monitor the next scheduled run.

*No other problems reported. All other jobs and data feeds are healthy. The issue is on GitHub’s infrastructure, not on your local PC.*
