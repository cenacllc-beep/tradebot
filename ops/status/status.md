# Backup AI status

Generated 2026-12-04 07:35 La Paz (2026-12-04T11:35:28Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.6 | 3.0 |
| plan10.yml | manual-only | 489.8 | - |
| plan11.yml | manual-only | 45.7 | - |
| plan15.yml | manual-only | 369.9 | - |
| plan16.yml | manual-only | 360.3 | - |
| plan17.yml | manual-only | 360.3 | - |
| plan18.yml | manual-only | 340.6 | - |
| plan19.yml | running | 1.7 | 3.0 |
| plan20.yml | manual-only | 38.5 | - |
| plan21.yml | ok | 10.6 | 30.0 |
| plan22.yml | manual-only | 39.6 | - |
| plan23.yml | ok | 2.9 | 3.0 |
| plan24.yml | failed | 20.7 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 371.0 | - |
| probe19.yml | manual-only | 201.5 | - |
| probe22.yml | manual-only | 45.8 | - |
| tradebot-scan.yml | ok | 6.2 | 26.5 |
| tradebot-settle.yml | ok | 1.2 | 26.0 |
| trial-scan-backstop.yml | ok | 1.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T11:35:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-04T11:25:19Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 42.5 | - |
| research/results | info | 2026-12-03T14:59:39Z | 20.6 | - |
| trial | ok | 2026-12-04T10:25:31Z | 1.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects artifact patterns with relative `..` pathing, so the upload step errors out and fails the job. The subsequent git commit/push/rebase sequence actually succeeds, but the job is already marked failed.

**Suggested next step**  
Change the `path` input in the workflow to an absolute path without `..` (e.g., `/home/runner/work/tradebot/plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path) so the artifact upload passes.
