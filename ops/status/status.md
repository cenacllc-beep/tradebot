# Backup AI status

Generated 2026-12-17 04:49 La Paz (2026-12-17T08:49:55Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan23.yml: no run for 6.5 h (schedule allows 3.0 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.1 | 3.0 |
| plan10.yml | manual-only | 799.1 | - |
| plan11.yml | manual-only | 355.0 | - |
| plan15.yml | manual-only | 679.1 | - |
| plan16.yml | manual-only | 669.5 | - |
| plan17.yml | manual-only | 669.5 | - |
| plan18.yml | manual-only | 649.8 | - |
| plan19.yml | running | 3.1 | 3.0 |
| plan20.yml | manual-only | 347.7 | - |
| plan21.yml | ok | 16.7 | 30.0 |
| plan22.yml | manual-only | 348.9 | - |
| plan23.yml | stale | 6.5 | 3.0 |
| plan24.yml | ok | 13.4 | 30.0 |
| plan26.yml | manual-only | 182.2 | - |
| plan27.yml | running | 4.4 | - |
| plan28.yml | ok | 2.7 | 28.4 |
| plan29.yml | manual-only | 182.2 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 680.2 | - |
| probe19.yml | manual-only | 510.7 | - |
| probe22.yml | manual-only | 355.0 | - |
| probe27.yml | manual-only | 187.1 | - |
| tradebot-scan.yml | ok | 1.4 | 26.5 |
| tradebot-settle.yml | ok | 8.2 | 26.0 |
| trial-scan-backstop.yml | ok | 1.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-17T08:49:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-17T08:25:20Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 351.7 | - |
| research/results | info | 2026-12-17T03:52:27Z | 5.0 | - |
| trial | ok | 2026-12-17T00:59:24Z | 7.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

**Problem:** `plan23.yml` has not run for 6.5 hours; its schedule allows a maximum 3-hour gap.

**Likely cause:** The GitHub Actions scheduler is delayed or the workflow’s `on.schedule` cron expression is incorrect / the workflow was disabled. GitHub’s scheduled runs are best-effort and can run late, but a 6.5-hour gap exceeds normal variance.

**Suggested next step:** Open the workflow file (`.github/workflows/plan23.yml`) and verify the `schedule.cron` line is valid and the workflow is not disabled. Then manually trigger a run (Actions → plan23 → “Run workflow”) to confirm it executes. If it runs manually, the issue is scheduler timing; if it fails, inspect the run log for errors.

**Note:** I cannot see your local machine; if the workflow depends on a self-hosted runner, ensure that runner is online and registered.
