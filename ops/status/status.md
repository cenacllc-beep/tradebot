# Backup AI status

Generated 2026-12-10 22:08 La Paz (2026-12-11T02:08:13Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.5 | 3.0 |
| plan10.yml | manual-only | 648.4 | - |
| plan11.yml | manual-only | 204.3 | - |
| plan15.yml | manual-only | 528.4 | - |
| plan16.yml | manual-only | 518.8 | - |
| plan17.yml | manual-only | 518.8 | - |
| plan18.yml | manual-only | 499.1 | - |
| plan19.yml | ok | 6.5 | 3.0 |
| plan20.yml | manual-only | 197.0 | - |
| plan21.yml | ok | 5.1 | 30.0 |
| plan22.yml | manual-only | 198.2 | - |
| plan23.yml | running | 2.5 | 3.0 |
| plan24.yml | failed | 26.0 | 30.0 |
| plan26.yml | manual-only | 31.5 | - |
| plan27.yml | running | 0.8 | - |
| plan28.yml | ok | 11.5 | 28.4 |
| plan29.yml | manual-only | 31.5 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 529.5 | - |
| probe19.yml | manual-only | 360.0 | - |
| probe22.yml | manual-only | 204.3 | - |
| probe27.yml | manual-only | 36.5 | - |
| tradebot-scan.yml | ok | 6.2 | 26.5 |
| tradebot-settle.yml | ok | 18.2 | 26.0 |
| trial-scan-backstop.yml | ok | 6.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-11T02:07:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-11T00:25:19Z | 1.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 201.0 | - |
| research/results | info | 2026-12-11T00:38:56Z | 1.5 | - |
| trial | ok | 2026-12-10T07:54:13Z | 18.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — plan24.yml (failed)**

**Problem**  
The `actions/upload-artifact` step failed with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`

**Likely cause**  
The workflow passes a path containing `..` to `actions/upload-artifact`. GitHub Actions rejects any `path` value that uses `..` (or `.`) for security reasons. The store directory lives one level above the repository checkout (`../plan24_store`), so the relative path triggers the error.

**Suggested next step**  
Change the `path` input to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or move/copy the store contents into a subdirectory of the workspace (e.g., `${{ github.workspace }}/plan24_store`) before uploading. The rest of the job (data fetch, commit, rebase, push) succeeded, so only the artifact-upload step needs fixing.
