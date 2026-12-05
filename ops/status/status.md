# Backup AI status

Generated 2026-12-04 22:31 La Paz (2026-12-05T02:31:49Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.8 | 3.0 |
| plan10.yml | manual-only | 504.8 | - |
| plan11.yml | manual-only | 60.7 | - |
| plan15.yml | manual-only | 384.8 | - |
| plan16.yml | manual-only | 375.2 | - |
| plan17.yml | manual-only | 375.2 | - |
| plan18.yml | manual-only | 355.5 | - |
| plan19.yml | running | 0.8 | 3.0 |
| plan20.yml | manual-only | 53.4 | - |
| plan21.yml | ok | 25.6 | 30.0 |
| plan22.yml | manual-only | 54.5 | - |
| plan23.yml | ok | 1.6 | 3.0 |
| plan24.yml | failed | 8.5 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 385.9 | - |
| probe19.yml | manual-only | 216.4 | - |
| probe22.yml | manual-only | 60.7 | - |
| tradebot-scan.yml | ok | 1.2 | 26.5 |
| tradebot-settle.yml | ok | 1.2 | 26.0 |
| trial-scan-backstop.yml | ok | 1.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T02:31:22Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-05T02:05:31Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 57.4 | - |
| research/results | info | 2026-12-03T14:59:39Z | 35.5 | - |
| trial | ok | 2026-12-05T01:23:51Z | 1.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status report – plan24.yml (failed)**  

**Problem**  
The `actions/upload-artifact` step fails with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`

**Likely cause**  
The workflow sets `PLAN24_STORE` to a path that contains `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). The upload-artifact action rejects any pattern using `..` or `.`.

**Suggested next step**  
Change the store path to an absolute path without `..` (e.g., `/home/runner/work/plan24_store` or a subdirectory of `${{ github.workspace }}`). Update the `PLAN24_STORE` env var in the workflow file accordingly.

---

**Note**  
The git push rejection (`fetch first`) is handled by the script’s rebase-and-retry logic and succeeds afterward; it is not the cause of the workflow failure. No other jobs or data feeds are affected.
