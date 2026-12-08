# Backup AI status

Generated 2026-12-08 14:23 La Paz (2026-12-08T18:23:06Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.2 | 3.0 |
| plan10.yml | manual-only | 592.6 | - |
| plan11.yml | manual-only | 148.5 | - |
| plan15.yml | manual-only | 472.7 | - |
| plan16.yml | manual-only | 463.1 | - |
| plan17.yml | manual-only | 463.1 | - |
| plan18.yml | manual-only | 443.4 | - |
| plan19.yml | running | 5.3 | 3.0 |
| plan20.yml | manual-only | 141.3 | - |
| plan21.yml | ok | 1.4 | 30.0 |
| plan22.yml | manual-only | 142.4 | - |
| plan23.yml | running | 1.5 | 3.0 |
| plan24.yml | failed | 19.5 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 473.8 | - |
| probe19.yml | manual-only | 304.3 | - |
| probe22.yml | manual-only | 148.6 | - |
| tradebot-scan.yml | ok | 2.7 | 26.5 |
| tradebot-settle.yml | ok | 12.1 | 26.0 |
| trial-scan-backstop.yml | ok | 3.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T18:22:35Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-08T18:05:19Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 145.3 | - |
| research/results | info | 2026-12-03T14:59:39Z | 123.4 | - |
| trial | ok | 2026-12-08T06:15:58Z | 12.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — plan24.yml (failed)**  

**Problem 1: Artifact upload fails**  
- **Log evidence:** `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
- **Likely cause:** The `actions/upload-artifact` step uses a path containing `..`, which the action rejects.  
- **Next step:** Change the `path` input to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or a workspace-relative path without `..`.  

**Problem 2: Git push initially rejected (but later succeeds after rebase)**  
- **Log evidence:** First push fails with `! [rejected] HEAD -> main (fetch first)`; the script then rebases and pushes successfully (`Successfully rebased and updated refs/heads.main` and `37bc034b..dd346923 HEAD -> main`).  
- **Likely cause:** Another workflow or user pushed to `main` between checkout and push. The retry logic handles it, so this is not the cause of the overall failure.  
- **Next step:** No action needed; the rebase/retry logic works.  

**Overall:** The job fails because the artifact-upload step errors out. Fix the artifact path and the workflow should pass.
