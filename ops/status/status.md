# Backup AI status

Generated 2026-12-08 23:21 La Paz (2026-12-09T03:21:48Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 7.0 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.7 | 3.0 |
| plan10.yml | manual-only | 601.6 | - |
| plan11.yml | manual-only | 157.5 | - |
| plan15.yml | manual-only | 481.6 | - |
| plan16.yml | manual-only | 472.1 | - |
| plan17.yml | manual-only | 472.0 | - |
| plan18.yml | manual-only | 452.4 | - |
| plan19.yml | running | 2.7 | 3.0 |
| plan20.yml | manual-only | 150.2 | - |
| plan21.yml | ok | 10.4 | 30.0 |
| plan22.yml | manual-only | 151.4 | - |
| plan23.yml | stale | 7.0 | 3.0 |
| plan24.yml | failed | 6.0 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 482.8 | - |
| probe19.yml | manual-only | 313.2 | - |
| probe22.yml | manual-only | 157.6 | - |
| tradebot-scan.yml | ok | 11.7 | 26.5 |
| tradebot-settle.yml | ok | 21.1 | 26.0 |
| trial-scan-backstop.yml | ok | 11.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-09T03:21:21Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-09T03:05:23Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 154.2 | - |
| research/results | info | 2026-12-03T14:59:39Z | 132.4 | - |
| trial | ok | 2026-12-08T06:15:58Z | 21.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report**

**1. plan23.yml — stale (no run for 7 h, schedule expects ≤3 h)**  
*Likely cause*: The scheduled trigger didn’t fire — common reasons are a paused workflow, a concurrency limit blocking new runs, or the GitHub Actions scheduler being delayed.  
*Next step*: Open the workflow in the Actions tab, check “Run workflow” → “Run workflow” manually once. If it runs, the schedule is intact; if not, verify the workflow file isn’t disabled and that no `concurrency` group is starving it.

**2. plan24.yml — failed (latest run error)**  
*Likely cause*: The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub now rejects. The step fails, so the job ends with an error even though the later git commit/push succeeds.  
*Next step*: In the workflow file, change the artifact `path` to an absolute path without `..` (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside `${{ github.workspace }}`). Re-run the workflow to confirm the upload succeeds.

*Note*: I cannot see your local PC; if plan23’s schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
