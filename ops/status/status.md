# Backup AI status

Generated 2026-12-16 11:23 La Paz (2026-12-16T15:23:01Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan19.yml: no run for 3.6 h (schedule allows 3.0 h)
- research/data/plan19 last committed 4.0 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.5 | 3.0 |
| plan10.yml | manual-only | 781.6 | - |
| plan11.yml | manual-only | 337.5 | - |
| plan15.yml | manual-only | 661.6 | - |
| plan16.yml | manual-only | 652.1 | - |
| plan17.yml | manual-only | 652.0 | - |
| plan18.yml | manual-only | 632.4 | - |
| plan19.yml | stale | 8.9 | 3.0 |
| plan20.yml | manual-only | 330.3 | - |
| plan21.yml | ok | 14.0 | 30.0 |
| plan22.yml | manual-only | 331.4 | - |
| plan23.yml | running | 3.0 | 3.0 |
| plan24.yml | ok | 11.0 | 30.0 |
| plan26.yml | manual-only | 164.8 | - |
| plan27.yml | running | 2.0 | - |
| plan28.yml | ok | 3.6 | 28.4 |
| plan29.yml | manual-only | 164.7 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 662.8 | - |
| probe19.yml | manual-only | 493.2 | - |
| probe22.yml | manual-only | 337.6 | - |
| probe27.yml | manual-only | 169.7 | - |
| tradebot-scan.yml | ok | 2.8 | 26.5 |
| tradebot-settle.yml | ok | 6.5 | 26.0 |
| trial-scan-backstop.yml | ok | 0.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-16T15:22:10Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-16T11:25:19Z | 4.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 334.3 | - |
| research/results | info | 2026-12-16T12:44:01Z | 2.7 | - |
| trial | ok | 2026-12-16T08:49:19Z | 6.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – GitHub Actions (2026-12-16 15:23 UTC)**

| Problem | Likely Cause | Suggested Next Step |
|---------|--------------|---------------------|
| `plan19.yml` workflow stale – no run for 3.6 h (schedule allows 3.0 h) | Scheduled trigger didn’t fire (cron missed, runner busy, or workflow disabled). | Open the **Actions** tab for `plan19.yml` and check the last scheduled run – look for “skipped”, “failed”, or “queued” status. If the workflow uses a self‑hosted runner on your PC, verify that machine is online and the runner service is running. |
| `research/data/plan19` data stale – last commit 4.0 h ago (limit 3 h) | Data commit is produced by the `plan19.yml` run; since the workflow hasn’t run, no new commit was pushed. | Fix the workflow run above; the data feed should update automatically on the next successful run. If the data is pushed from a local script on your PC, ensure that script ran and pushed successfully. |

*No other jobs or data feeds show problems. The user’s PC is not visible from here; if either workflow or data push runs on a self‑hosted runner or local script, confirm that environment is healthy.*
