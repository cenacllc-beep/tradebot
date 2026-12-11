# Backup AI status

Generated 2026-12-11 10:35 La Paz (2026-12-11T14:35:50Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48699767250)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.4 | 3.0 |
| plan10.yml | manual-only | 660.8 | - |
| plan11.yml | manual-only | 216.7 | - |
| plan15.yml | manual-only | 540.9 | - |
| plan16.yml | manual-only | 531.3 | - |
| plan17.yml | manual-only | 531.3 | - |
| plan18.yml | manual-only | 511.6 | - |
| plan19.yml | running | 4.5 | 3.0 |
| plan20.yml | manual-only | 209.5 | - |
| plan21.yml | ok | 17.5 | 30.0 |
| plan22.yml | manual-only | 210.6 | - |
| plan23.yml | running | 4.0 | 3.0 |
| plan24.yml | failed | 11.9 | 30.0 |
| plan26.yml | manual-only | 44.0 | - |
| plan27.yml | running | 3.2 | - |
| plan28.yml | ok | 2.8 | 28.4 |
| plan29.yml | manual-only | 44.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 542.0 | - |
| probe19.yml | manual-only | 372.5 | - |
| probe22.yml | manual-only | 216.8 | - |
| probe27.yml | manual-only | 48.9 | - |
| tradebot-scan.yml | ok | 18.7 | 26.5 |
| tradebot-settle.yml | ok | 5.2 | 26.0 |
| trial-scan-backstop.yml | ok | 5.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-11T14:35:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-11T14:25:20Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 213.5 | - |
| research/results | info | 2026-12-11T12:01:59Z | 2.6 | - |
| trial | ok | 2026-12-11T09:25:58Z | 5.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed run**

**1. Artifact upload failed**  
`actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because it contains `..`. GitHub Actions no longer allows relative paths with `..` in the `path` input.  
*Next step:* Change the workflow to use an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) or copy the store into the workspace before uploading.

**2. Git push race condition (recovered)**  
The first push was rejected because another process had already pushed to `main`. The workflow’s retry loop (`git pull --rebase` then push) succeeded on the second attempt, so the commit landed.  
*Next step:* No immediate fix needed—the retry logic worked. If this happens often, consider adding a short random sleep before the first push or using a dedicated branch/PR instead of pushing straight to `main`.

**3. Incomplete data download**  
Log shows `download finished; still to fetch: {"market_days": 82, "metar_files": 68}`. The run ended with 82 market-days and 68 metar files still missing.  
*Next step:* Investigate why those items weren’t fetched (rate limits, source availability, or logic bug in the downloader). Re-run the workflow after the fix; the missing data should be picked up on the next scheduled run.

**4. Node.js 20 deprecation warning**  
Only a warning; the action runs on Node 24. No action required unless you pin the action version.

No other jobs or feeds are affected. The user’s local machine is not visible from here; if the downloader needs local credentials or network access, that would need to be checked on the PC.
