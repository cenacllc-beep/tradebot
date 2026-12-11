# Backup AI status

Generated 2026-12-11 07:06 La Paz (2026-12-11T11:06:48Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48699767250)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.9 | 3.0 |
| plan10.yml | manual-only | 657.4 | - |
| plan11.yml | manual-only | 213.2 | - |
| plan15.yml | manual-only | 537.4 | - |
| plan16.yml | manual-only | 527.8 | - |
| plan17.yml | manual-only | 527.8 | - |
| plan18.yml | manual-only | 508.1 | - |
| plan19.yml | running | 1.0 | 3.0 |
| plan20.yml | manual-only | 206.0 | - |
| plan21.yml | ok | 14.0 | 30.0 |
| plan22.yml | manual-only | 207.1 | - |
| plan23.yml | running | 0.5 | 3.0 |
| plan24.yml | failed | 8.4 | 30.0 |
| plan26.yml | manual-only | 40.5 | - |
| plan27.yml | manual-only | 4.8 | - |
| plan28.yml | ok | 20.5 | 28.4 |
| plan29.yml | manual-only | 40.5 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 538.5 | - |
| probe19.yml | manual-only | 369.0 | - |
| probe22.yml | manual-only | 213.3 | - |
| probe27.yml | manual-only | 45.4 | - |
| tradebot-scan.yml | ok | 15.2 | 26.5 |
| tradebot-settle.yml | ok | 1.7 | 26.0 |
| trial-scan-backstop.yml | ok | 1.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-11T11:06:20Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-11T11:05:22Z | 0.0 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 210.0 | - |
| research/results | info | 2026-12-11T10:35:10Z | 0.5 | - |
| trial | ok | 2026-12-11T09:25:58Z | 1.7 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml – failed run**

1. **Artifact upload uses an invalid path**  
   `actions/upload-artifact` received `path: /home/runner/work/tradebot/tradebot/../plan24_store`. The `..` component is rejected by the action (“Relative pathing '.' and '..' is not allowed”).  
   *Next step:* Change the workflow to use an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) or copy the store into the workspace before uploading.

2. **Git push initially rejected (concurrent update)**  
   The first `git push` failed because another job had already pushed to `main`. The built-in retry loop (`git pull --rebase` then push) succeeded on the second attempt, so this is a transient race, not a permanent error.  
   *Next step:* No code change needed; the retry logic handled it. If races become frequent, consider serialising the commit/push step or using a dedicated branch.

3. **Data download incomplete**  
   Log shows `still to fetch: {"market_days": 82, "metar_files": 68}`. The run ended with missing market-day and metar files.  
   *Next step:* Investigate why the fetcher stopped early (rate limits, timeouts, source changes). Re-run the workflow; if the gap persists, check the fetcher script’s error handling and pagination logic.

**Note:** The git push recovery happened on the runner; no action is required on your local machine.
