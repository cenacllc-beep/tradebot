# Backup AI status

Generated 2026-12-13 08:46 La Paz (2026-12-13T12:46:05Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.7 | 3.0 |
| plan10.yml | manual-only | 707.0 | - |
| plan11.yml | manual-only | 262.9 | - |
| plan15.yml | manual-only | 587.0 | - |
| plan16.yml | manual-only | 577.5 | - |
| plan17.yml | manual-only | 577.4 | - |
| plan18.yml | manual-only | 557.8 | - |
| plan19.yml | running | 3.7 | 3.0 |
| plan20.yml | manual-only | 255.7 | - |
| plan21.yml | ok | 15.8 | 30.0 |
| plan22.yml | manual-only | 256.8 | - |
| plan23.yml | running | 1.0 | 3.0 |
| plan24.yml | failed | 11.6 | 30.0 |
| plan26.yml | manual-only | 90.2 | - |
| plan27.yml | running | 4.2 | - |
| plan28.yml | ok | 3.0 | 28.4 |
| plan29.yml | manual-only | 90.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 588.2 | - |
| probe19.yml | manual-only | 418.6 | - |
| probe22.yml | manual-only | 263.0 | - |
| probe27.yml | manual-only | 95.1 | - |
| tradebot-scan.yml | ok | 16.9 | 26.5 |
| tradebot-settle.yml | ok | 5.0 | 26.0 |
| trial-scan-backstop.yml | ok | 5.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T12:45:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-13T12:25:22Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 259.6 | - |
| research/results | info | 2026-12-13T09:55:25Z | 2.8 | - |
| trial | ok | 2026-12-13T07:44:12Z | 5.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed run**

**1. Artifact upload uses an invalid path**  
`actions/upload-artifact` received `path: /home/runner/work/tradebot/tradebot/../plan24_store`. GitHub Actions forbids `..` in the path pattern, so the upload step errors out and fails the job.

*Next step:* Change the workflow to use an absolute path (e.g. `${{ github.workspace }}/../plan24_store` resolved to a clean absolute path) or copy the store into `$GITHUB_WORKSPACE/plan24_store` before uploading.

**2. Git push initially rejected (race with another runner)**  
The first `git push` was rejected because the remote had new commits. The workflow’s retry loop (`git pull --rebase` then push) succeeded on the second attempt, so this is transient.

*Next step:* No code change needed; the existing retry logic handled it. If it happens often, consider adding a short random sleep before the first push to reduce collisions.

**3. Data download incomplete**  
Log shows `still to fetch: {"market_days": 80, "metar_files": 68}`. The run ended with 80 market-days and 68 metar files not yet retrieved.

*Next step:* Re-run the workflow (or wait for the next scheduled run) to pick up the remaining files. If the gap persists, check the downloader’s rate-limit handling or source availability.

**4. Node.js 20 deprecation warning**  
Only a warning; the action still runs on Node 24. No functional impact.

*Next step:* Update `actions/upload-artifact` to a newer version that supports Node 20+ when convenient.
