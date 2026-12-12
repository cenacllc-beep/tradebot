# Backup AI status

Generated 2026-12-12 05:31 La Paz (2026-12-12T09:31:16Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.0 | 3.0 |
| plan10.yml | manual-only | 679.8 | - |
| plan11.yml | manual-only | 235.7 | - |
| plan15.yml | manual-only | 559.8 | - |
| plan16.yml | manual-only | 550.2 | - |
| plan17.yml | manual-only | 550.2 | - |
| plan18.yml | manual-only | 530.5 | - |
| plan19.yml | ok | 5.4 | 3.0 |
| plan20.yml | manual-only | 228.4 | - |
| plan21.yml | ok | 11.3 | 30.0 |
| plan22.yml | manual-only | 229.5 | - |
| plan23.yml | running | 1.0 | 3.0 |
| plan24.yml | failed | 7.0 | 30.0 |
| plan26.yml | manual-only | 62.9 | - |
| plan27.yml | running | 2.0 | - |
| plan28.yml | ok | 18.1 | 28.4 |
| plan29.yml | manual-only | 62.9 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 560.9 | - |
| probe19.yml | manual-only | 391.4 | - |
| probe22.yml | manual-only | 235.7 | - |
| probe27.yml | manual-only | 67.8 | - |
| tradebot-scan.yml | ok | 12.4 | 26.5 |
| tradebot-settle.yml | ok | 24.1 | 26.0 |
| trial-scan-backstop.yml | ok | 12.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T09:30:20Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-12T09:25:19Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 232.4 | - |
| research/results | info | 2026-12-12T06:23:55Z | 3.1 | - |
| trial | ok | 2026-12-11T09:25:58Z | 24.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions now rejects artifact patterns with relative `..` pathing, so the upload step errors out and fails the job. The subsequent git commit/push steps run but the job has already failed.

**Suggested next step**  
The fix requires changing the `path:` value in the workflow YAML to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path without `..`). However, workflow files are frozen per project rules, so this cannot be changed here. A human reviewer must decide whether to make an exception or adjust the store location.
