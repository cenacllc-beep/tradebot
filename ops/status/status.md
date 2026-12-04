# Backup AI status

Generated 2026-12-04 18:31 La Paz (2026-12-04T22:31:48Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 4.6 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.5 | 3.0 |
| plan10.yml | manual-only | 500.8 | - |
| plan11.yml | manual-only | 56.7 | - |
| plan15.yml | manual-only | 380.8 | - |
| plan16.yml | manual-only | 371.2 | - |
| plan17.yml | manual-only | 371.2 | - |
| plan18.yml | manual-only | 351.5 | - |
| plan19.yml | running | 3.5 | 3.0 |
| plan20.yml | manual-only | 49.4 | - |
| plan21.yml | ok | 21.6 | 30.0 |
| plan22.yml | manual-only | 50.5 | - |
| plan23.yml | stale | 4.6 | 3.0 |
| plan24.yml | failed | 4.5 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 381.9 | - |
| probe19.yml | manual-only | 212.4 | - |
| probe22.yml | manual-only | 56.7 | - |
| tradebot-scan.yml | ok | 8.8 | 26.5 |
| tradebot-settle.yml | ok | 12.1 | 26.0 |
| trial-scan-backstop.yml | ok | 8.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T22:31:21Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-04T22:25:21Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 53.4 | - |
| research/results | info | 2026-12-03T14:59:39Z | 31.5 | - |
| trial | ok | 2026-12-04T10:25:31Z | 12.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan23.yml (stale — no run for 4.6 h, schedule expects ≤3 h)**  
Likely cause: the scheduled trigger didn’t fire (cron syntax error, workflow disabled, or GitHub’s scheduler was delayed).  
Next step: open the workflow file, verify the `on.schedule.cron` expression is correct and the workflow is enabled; then check the “Actions” tab for any queued runs or scheduler notices.

**plan24.yml (failed — artifact upload error)**  
Likely cause: the `upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects.  
Next step: edit the workflow YAML so the `path:` value points to a directory inside the workspace (e.g., `plan24_store` or `${{ github.workspace }}/plan24_store`) instead of traversing upward with `..`.

*Note: I cannot see your local PC; if the schedule relies on a self-hosted runner that’s offline, that would also explain the stale run.*
