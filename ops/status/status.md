# Backup AI status

Generated 2026-12-03 19:37 La Paz (2026-12-03T23:37:32Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: scheduled but has never run
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.1 | 3.0 |
| plan10.yml | manual-only | 477.9 | - |
| plan11.yml | manual-only | 33.8 | - |
| plan15.yml | manual-only | 357.9 | - |
| plan16.yml | manual-only | 348.3 | - |
| plan17.yml | manual-only | 348.3 | - |
| plan18.yml | manual-only | 328.6 | - |
| plan19.yml | ok | 5.5 | 3.0 |
| plan20.yml | manual-only | 26.5 | - |
| plan21.yml | ok | 3.1 | 30.0 |
| plan22.yml | manual-only | 27.6 | - |
| plan23.yml | no-runs | - | 3.0 |
| plan24.yml | failed | 8.8 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 359.0 | - |
| probe19.yml | manual-only | 189.5 | - |
| probe22.yml | manual-only | 33.8 | - |
| tradebot-scan.yml | ok | 19.6 | 26.5 |
| tradebot-settle.yml | ok | 3.6 | 26.0 |
| trial-scan-backstop.yml | ok | 3.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-03T23:37:03Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-03T23:25:20Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 30.5 | - |
| research/results | info | 2026-12-03T14:59:39Z | 8.6 | - |
| trial | ok | 2026-12-03T19:58:30Z | 3.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report**

**1. plan24.yml — latest run failed**  
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects artifact paths with relative traversal. The upload step errors out, which marks the job failed even though the later commit/push succeeds after a rebase.  
**Next step:** Edit the workflow to use an absolute path or a path relative to the workspace root (e.g., `${{ github.workspace }}/../plan24_store` or move the store inside the workspace).

**2. plan23.yml — scheduled but has never run**  
**Likely cause:** The schedule trigger may be misconfigured (wrong cron syntax, timezone assumption, or the workflow file isn’t on the default branch), or the schedule simply hasn’t fired yet.  
**Next step:** Check the workflow’s `on.schedule.cron` value and confirm the file is on `main`. If the cron looks correct, wait for the next scheduled time or trigger a manual run to verify it works.

**Note:** I cannot see your local PC; if plan23.yml was only added locally and not pushed, it will never run on GitHub.
