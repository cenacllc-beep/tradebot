# Backup AI status

Generated 2026-12-12 02:05 La Paz (2026-12-12T06:05:29Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48699767250)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.9 | 3.0 |
| plan10.yml | manual-only | 676.3 | - |
| plan11.yml | manual-only | 232.2 | - |
| plan15.yml | manual-only | 556.4 | - |
| plan16.yml | manual-only | 546.8 | - |
| plan17.yml | manual-only | 546.8 | - |
| plan18.yml | manual-only | 527.1 | - |
| plan19.yml | running | 2.0 | 3.0 |
| plan20.yml | manual-only | 225.0 | - |
| plan21.yml | ok | 7.9 | 30.0 |
| plan22.yml | manual-only | 226.1 | - |
| plan23.yml | running | 3.0 | 3.0 |
| plan24.yml | failed | 3.6 | 30.0 |
| plan26.yml | manual-only | 59.5 | - |
| plan27.yml | running | 3.6 | - |
| plan28.yml | ok | 14.7 | 28.4 |
| plan29.yml | manual-only | 59.5 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 557.5 | - |
| probe19.yml | manual-only | 388.0 | - |
| probe22.yml | manual-only | 232.3 | - |
| probe27.yml | manual-only | 64.4 | - |
| tradebot-scan.yml | ok | 9.0 | 26.5 |
| tradebot-settle.yml | ok | 20.6 | 26.0 |
| trial-scan-backstop.yml | ok | 9.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T06:00:09Z | 0.1 | 6 |
| research/data/plan19 | ok | 2026-12-12T05:25:20Z | 0.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 229.0 | - |
| research/results | info | 2026-12-12T01:38:21Z | 4.5 | - |
| trial | ok | 2026-12-11T09:25:58Z | 20.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed run**

**Likely cause**  
The `actions/upload-artifact` step failed because the path given (`/home/runner/work/tradebot/tradebot/../plan24_store`) contains `..`, which GitHub Actions no longer allows. The job also logged that 82 market-days and 68 metar-files remain to be fetched, but the immediate blocker is the artifact upload error.

**Suggested next step**  
Change the `path` input in the workflow to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) so it contains no `..` segments. Re-run the workflow after that fix.
