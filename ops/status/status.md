# Backup AI status

Generated 2026-12-12 00:31 La Paz (2026-12-12T04:31:02Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48699767250)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.4 | 3.0 |
| plan10.yml | manual-only | 674.8 | - |
| plan11.yml | manual-only | 230.7 | - |
| plan15.yml | manual-only | 554.8 | - |
| plan16.yml | manual-only | 545.2 | - |
| plan17.yml | manual-only | 545.2 | - |
| plan18.yml | manual-only | 525.5 | - |
| plan19.yml | running | 0.4 | 3.0 |
| plan20.yml | manual-only | 223.4 | - |
| plan21.yml | ok | 6.3 | 30.0 |
| plan22.yml | manual-only | 224.5 | - |
| plan23.yml | running | 1.4 | 3.0 |
| plan24.yml | failed | 2.0 | 30.0 |
| plan26.yml | manual-only | 57.9 | - |
| plan27.yml | running | 2.1 | - |
| plan28.yml | ok | 13.1 | 28.4 |
| plan29.yml | manual-only | 57.9 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 555.9 | - |
| probe19.yml | manual-only | 386.4 | - |
| probe22.yml | manual-only | 230.7 | - |
| probe27.yml | manual-only | 62.8 | - |
| tradebot-scan.yml | ok | 7.4 | 26.5 |
| tradebot-settle.yml | ok | 19.1 | 26.0 |
| trial-scan-backstop.yml | ok | 7.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T04:30:35Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-12T04:09:40Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 227.4 | - |
| research/results | info | 2026-12-12T01:38:21Z | 2.9 | - |
| trial | ok | 2026-12-11T09:25:58Z | 19.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids relative paths that escape the workspace, so the upload fails and marks the job failed. The subsequent git commit/push retry logic actually succeeds (it rebases and pushes on the second attempt), but the job status is already failed because of the artifact error.

**Suggested next step**  
Change the artifact `path` in the workflow to an absolute path inside the workspace (e.g., `${{ github.workspace }}/../plan24_store` won’t work either—use a path like `/home/runner/work/tradebot/plan24_store` or create the store directory under `${{ github.workspace }}` and reference it without `..`).
