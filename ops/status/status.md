# Backup AI status

Generated 2026-12-12 22:18 La Paz (2026-12-13T02:18:55Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.4 | 3.0 |
| plan10.yml | manual-only | 696.5 | - |
| plan11.yml | manual-only | 252.4 | - |
| plan15.yml | manual-only | 576.6 | - |
| plan16.yml | manual-only | 567.0 | - |
| plan17.yml | manual-only | 567.0 | - |
| plan18.yml | manual-only | 547.3 | - |
| plan19.yml | ok | 5.7 | 3.0 |
| plan20.yml | manual-only | 245.2 | - |
| plan21.yml | ok | 5.4 | 30.0 |
| plan22.yml | manual-only | 246.3 | - |
| plan23.yml | running | 1.4 | 3.0 |
| plan24.yml | failed | 1.1 | 30.0 |
| plan26.yml | manual-only | 79.7 | - |
| plan27.yml | running | 3.8 | - |
| plan28.yml | ok | 11.4 | 28.4 |
| plan29.yml | manual-only | 79.7 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 577.7 | - |
| probe19.yml | manual-only | 408.2 | - |
| probe22.yml | manual-only | 252.5 | - |
| probe27.yml | manual-only | 84.6 | - |
| tradebot-scan.yml | ok | 6.5 | 26.5 |
| tradebot-settle.yml | ok | 16.4 | 26.0 |
| trial-scan-backstop.yml | ok | 6.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T02:18:29Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-13T02:05:26Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 249.2 | - |
| research/results | info | 2026-12-12T21:34:00Z | 4.7 | - |
| trial | ok | 2026-12-12T09:54:50Z | 16.4 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects artifact paths that use relative `..` traversal.

**Suggested next step**  
Change the `path` input to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or a workspace-relative path without `..` (e.g., `../plan24_store` is still invalid; use `${{ github.workspace }}/../plan24_store` resolved to an absolute path in a prior step).

**Note**  
The git push rejection later in the log was handled by the script’s rebase-retry logic and succeeded; the job failure comes from the artifact upload error.
