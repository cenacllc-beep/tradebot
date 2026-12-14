# Backup AI status

Generated 2026-12-14 12:32 La Paz (2026-12-14T16:32:01Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.0 | 3.0 |
| plan10.yml | manual-only | 734.8 | - |
| plan11.yml | manual-only | 290.7 | - |
| plan15.yml | manual-only | 614.8 | - |
| plan16.yml | manual-only | 605.2 | - |
| plan17.yml | manual-only | 605.2 | - |
| plan18.yml | manual-only | 585.5 | - |
| plan19.yml | running | 1.0 | 3.0 |
| plan20.yml | manual-only | 283.4 | - |
| plan21.yml | ok | 20.4 | 30.0 |
| plan22.yml | manual-only | 284.6 | - |
| plan23.yml | running | 1.5 | 3.0 |
| plan24.yml | failed | 15.6 | 30.0 |
| plan26.yml | manual-only | 117.9 | - |
| plan27.yml | running | 1.9 | - |
| plan28.yml | ok | 2.0 | 28.4 |
| plan29.yml | manual-only | 117.9 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 615.9 | - |
| probe19.yml | manual-only | 446.4 | - |
| probe22.yml | manual-only | 290.7 | - |
| probe27.yml | manual-only | 122.8 | - |
| tradebot-scan.yml | ok | 0.7 | 26.5 |
| tradebot-settle.yml | ok | 8.3 | 26.0 |
| trial-scan-backstop.yml | ok | 0.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T16:31:26Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-14T16:25:01Z | 0.1 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 287.4 | - |
| research/results | info | 2026-12-14T13:57:05Z | 2.6 | - |
| trial | ok | 2026-12-14T08:16:10Z | 8.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — plan24.yml (failed)**  

**Problem 1: Artifact upload rejected the path**  
- **Log evidence**: `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
- **Likely cause**: The `actions/upload-artifact` step uses a path containing `..`, which GitHub Actions no longer permits.  
- **Next step**: In the workflow file, change the `path` input to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; use a path inside the workspace or set `working-directory` so the path is relative without `..`).

**Problem 2: Git push initially rejected (transient)**  
- **Log evidence**: `! [rejected] HEAD -> main (fetch first)` followed by a successful rebase and push.  
- **Likely cause**: Another run or user pushed to `main` between checkout and push. The workflow’s retry/rebase logic handled it, so this is not a permanent failure.  
- **Next step**: No action needed unless you want to avoid the race (e.g., use a dedicated branch or a lock).

**Problem 3: Node.js 20 deprecation warning**  
- **Log evidence**: `Node.js 20 is deprecated… actions/upload-artifact@ea165f8d… forced to run on Node.js 24`.  
- **Likely cause**: The pinned version of `actions/upload-artifact` targets Node 20, but runners now provide Node 24.  
- **Next step**: Update the action to a newer version that supports Node 24 (e.g., `actions/upload-artifact@v4`).

**Overall**: The workflow fails because the artifact upload step errors out. Fix the upload path and bump the action version; the git push race is already handled by the existing retry logic.
