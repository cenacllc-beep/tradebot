# Backup AI status

Generated 2026-12-04 15:03 La Paz (2026-12-04T19:03:31Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.1 | 3.0 |
| plan10.yml | manual-only | 497.3 | - |
| plan11.yml | manual-only | 53.2 | - |
| plan15.yml | manual-only | 377.3 | - |
| plan16.yml | manual-only | 367.8 | - |
| plan17.yml | manual-only | 367.7 | - |
| plan18.yml | manual-only | 348.1 | - |
| plan19.yml | running | 0.1 | 3.0 |
| plan20.yml | manual-only | 45.9 | - |
| plan21.yml | ok | 18.1 | 30.0 |
| plan22.yml | manual-only | 47.1 | - |
| plan23.yml | ok | 1.1 | 3.0 |
| plan24.yml | failed | 1.1 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 378.4 | - |
| probe19.yml | manual-only | 208.9 | - |
| probe22.yml | manual-only | 53.3 | - |
| tradebot-scan.yml | ok | 5.3 | 26.5 |
| tradebot-settle.yml | ok | 8.6 | 26.0 |
| trial-scan-backstop.yml | ok | 5.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T19:03:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-04T19:01:33Z | 0.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 49.9 | - |
| research/results | info | 2026-12-03T14:59:39Z | 28.1 | - |
| trial | ok | 2026-12-04T10:25:31Z | 8.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects patterns with relative `..` pathing, so the upload step errors out and fails the job. The subsequent git commit/push step still runs and succeeds, but the workflow is marked failed because of the upload error.

**Suggested next step**  
The fix requires changing the `path:` value in the workflow file (e.g., to an absolute path or a workspace-relative path without `..`). Since workflow files are frozen per your rules, I cannot propose that edit. A maintainer will need to update `plan24.yml` to use a valid artifact path.
