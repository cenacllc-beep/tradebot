# Backup AI status

Generated 2026-12-06 04:04 La Paz (2026-12-06T08:04:11Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- live20.yml: no run for 6.4 h (schedule allows 3.0 h)
- plan21.yml: no run for 55.1 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 6.4 | 3.0 |
| plan10.yml | manual-only | 534.3 | - |
| plan11.yml | manual-only | 90.2 | - |
| plan15.yml | manual-only | 414.4 | - |
| plan16.yml | manual-only | 404.8 | - |
| plan17.yml | manual-only | 404.8 | - |
| plan18.yml | manual-only | 385.1 | - |
| plan19.yml | ok | 6.4 | 3.0 |
| plan20.yml | manual-only | 83.0 | - |
| plan21.yml | stale | 55.1 | 30.0 |
| plan22.yml | manual-only | 84.1 | - |
| plan23.yml | ok | 0.6 | 3.0 |
| plan24.yml | failed | 14.1 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 415.5 | - |
| probe19.yml | manual-only | 245.9 | - |
| probe22.yml | manual-only | 90.3 | - |
| tradebot-scan.yml | ok | 7.1 | 26.5 |
| tradebot-settle.yml | ok | 7.5 | 26.0 |
| trial-scan-backstop.yml | ok | 7.5 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T07:43:08Z | 0.4 | 6 |
| research/data/plan19 | ok | 2026-12-06T07:05:19Z | 1.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 86.9 | - |
| research/results | info | 2026-12-03T14:59:39Z | 65.1 | - |
| trial | ok | 2026-12-06T00:58:45Z | 7.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**GitHub Actions Status Report — 2026-12-06**

| Workflow | State | Likely Cause | Suggested Next Step |
|----------|-------|--------------|---------------------|
| `live20.yml` | Stale (6.4 h since last run, schedule expects ≤3 h) | GitHub’s scheduled trigger can drift or be delayed when runners are busy; also possible the workflow was manually disabled or the schedule cron is misconfigured. | Check the workflow’s “Runs” tab for recent executions; verify the cron schedule in the YAML; if it looks correct, manually trigger a run to confirm it still works. |
| `plan21.yml` | Stale (55.1 h since last run, schedule expects ≤30 h) | Same class of issue as `live20.yml` — scheduler drift, runner saturation, or an accidental pause/disable. | Same steps: inspect recent runs, confirm cron, manually trigger once. |
| `plan24.yml` | Failed (run 47551081509) | The `actions/upload-artifact` step failed with **“Invalid pattern … Relative pathing '.' and '..' is not allowed.”** The path `/home/runner/work/tradebot/tradebot/../plan24_store` uses `..`, which the action now rejects. The subsequent git push/rebase succeeded, but the workflow fails because the artifact upload step errored. | Edit `plan24.yml` to use an absolute or workspace-relative path (e.g., `${{ github.workspace }}/../plan24_store` or a path inside `${{ github.workspace }}`) for the `path:` input of `actions/upload-artifact`. Re-run the workflow. |

**Notes**
- No other jobs or data feeds show problems.
- The stale workflows may simply be victims of GitHub’s scheduler latency; a manual run will confirm whether the workflow logic itself is healthy.
- The `plan24.yml` fix is a one-line path change in the workflow file — no code changes required.
