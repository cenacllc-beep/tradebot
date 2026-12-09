# Backup AI status

Generated 2026-12-09 11:18 La Paz (2026-12-09T15:18:37Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48164655475)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.6 | 3.0 |
| plan10.yml | manual-only | 613.5 | - |
| plan11.yml | manual-only | 169.4 | - |
| plan15.yml | manual-only | 493.6 | - |
| plan16.yml | manual-only | 484.0 | - |
| plan17.yml | manual-only | 484.0 | - |
| plan18.yml | manual-only | 464.3 | - |
| plan19.yml | running | 2.6 | 3.0 |
| plan20.yml | manual-only | 162.2 | - |
| plan21.yml | ok | 22.4 | 30.0 |
| plan22.yml | manual-only | 163.3 | - |
| plan23.yml | running | 0.5 | 3.0 |
| plan24.yml | failed | 17.9 | 30.0 |
| plan26.yml | running | 2.2 | - |
| plan27.yml | manual-only | 1.4 | - |
| plan28.yml | ok | 0.8 | 28.4 |
| plan29.yml | manual-only | 1.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 494.7 | - |
| probe19.yml | manual-only | 325.2 | - |
| probe22.yml | manual-only | 169.5 | - |
| probe27.yml | manual-only | 1.6 | - |
| tradebot-scan.yml | ok | 2.4 | 26.5 |
| tradebot-settle.yml | ok | 11.4 | 26.0 |
| trial-scan-backstop.yml | ok | 2.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-09T15:18:20Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-09T15:05:23Z | 0.2 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 166.2 | - |
| research/results | info | 2026-12-09T15:02:08Z | 0.3 | - |
| trial | ok | 2026-12-09T03:59:25Z | 11.3 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report – plan24.yml (failed run)**

**1. Artifact upload failed – invalid path**  
*Log:* `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
*Cause:* The `actions/upload-artifact` step uses a path containing `..`, which GitHub Actions no longer permits.  
*Next step:* Change the `path` input to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; use a path inside the workspace or set `working-directory` so the path is relative without `..`).

**2. Git push initially rejected (concurrent update)**  
*Log:* `! [rejected] HEAD -> main (fetch first)` then later `Successfully rebased and updated refs/heads/main.`  
*Cause:* Another workflow or user pushed to `main` between fetch and push. The script’s retry-with-rebase logic handled it, so the commit eventually landed.  
*Next step:* No code change needed; the retry loop works. If you want cleaner logs, consider `git push --force-with-lease` after rebase, but current behaviour is acceptable.

**3. Data download incomplete**  
*Log:* `download finished; still to fetch: {"market_days": 85, "metar_files": 68}`  
*Cause:* The daily fetch didn’t retrieve all expected market-day and metar files (likely rate limits or transient source errors).  
*Next step:* Re-run the workflow (it will retry missing files). If this persists, check the data-source API quotas or add a longer back-off in the fetcher.

**4. Node.js 20 deprecation warning**  
*Log:* `Node.js 20 is deprecated… forced to run on Node.js 24`  
*Cause:* `actions/upload-artifact` pins an old Node runtime.  
*Next step:* Upgrade the action to a newer version (e.g., `actions/upload-artifact@v4`) in the workflow file.

---

**Overall:** The run failed because the artifact upload step errored; the git commit/push and data fetch mostly succeeded. Fix the artifact path and upgrade the upload action, then re-run.
