# Backup AI status

Generated 2026-12-04 11:05 La Paz (2026-12-04T15:05:38Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan23.yml: no run for 6.3 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.2 | 3.0 |
| plan10.yml | manual-only | 493.3 | - |
| plan11.yml | manual-only | 49.2 | - |
| plan15.yml | manual-only | 373.4 | - |
| plan16.yml | manual-only | 363.8 | - |
| plan17.yml | manual-only | 363.8 | - |
| plan18.yml | manual-only | 344.1 | - |
| plan19.yml | ok | 5.2 | 3.0 |
| plan20.yml | manual-only | 42.0 | - |
| plan21.yml | ok | 14.1 | 30.0 |
| plan22.yml | manual-only | 43.1 | - |
| plan23.yml | stale | 6.3 | 3.0 |
| plan24.yml | failed | 24.2 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 374.5 | - |
| probe19.yml | manual-only | 205.0 | - |
| probe22.yml | manual-only | 49.3 | - |
| tradebot-scan.yml | ok | 1.4 | 26.5 |
| tradebot-settle.yml | ok | 4.7 | 26.0 |
| trial-scan-backstop.yml | ok | 1.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T15:05:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-04T14:25:19Z | 0.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 46.0 | - |
| research/results | info | 2026-12-03T14:59:39Z | 24.1 | - |
| trial | ok | 2026-12-04T10:25:31Z | 4.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report**

**plan23.yml (stale — no run for 6.3 h, schedule expects ≤3 h)**  
Likely cause: the scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backed up).  
Next step: check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab; if both look correct, manually trigger a run to confirm the runner picks it up.

**plan24.yml (failed — artifact upload error)**  
Likely cause: the `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions now rejects. The data download and git commit/push succeeded, but the job fails because the artifact step errors out.  
Next step: edit the workflow to reference the store directory with an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..` traversal), then re‑run.

*Note: I cannot see your local PC; if the plan23 schedule relies on a self‑hosted runner that’s offline, that would also explain the stall.*
