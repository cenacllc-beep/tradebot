# Backup AI status

Generated 2026-12-12 18:40 La Paz (2026-12-12T22:40:35Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.0 | 3.0 |
| plan10.yml | manual-only | 692.9 | - |
| plan11.yml | manual-only | 248.8 | - |
| plan15.yml | manual-only | 573.0 | - |
| plan16.yml | manual-only | 563.4 | - |
| plan17.yml | manual-only | 563.4 | - |
| plan18.yml | manual-only | 543.7 | - |
| plan19.yml | running | 2.0 | 3.0 |
| plan20.yml | manual-only | 241.6 | - |
| plan21.yml | ok | 1.8 | 30.0 |
| plan22.yml | manual-only | 242.7 | - |
| plan23.yml | running | 3.2 | 3.0 |
| plan24.yml | failed | 20.2 | 30.0 |
| plan26.yml | manual-only | 76.1 | - |
| plan27.yml | running | 0.1 | - |
| plan28.yml | ok | 7.7 | 28.4 |
| plan29.yml | manual-only | 76.0 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 574.1 | - |
| probe19.yml | manual-only | 404.6 | - |
| probe22.yml | manual-only | 248.9 | - |
| probe27.yml | manual-only | 81.0 | - |
| tradebot-scan.yml | ok | 2.8 | 26.5 |
| tradebot-settle.yml | ok | 12.8 | 26.0 |
| trial-scan-backstop.yml | ok | 3.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T22:21:19Z | 0.3 | 6 |
| research/data/plan19 | ok | 2026-12-12T22:25:19Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 245.6 | - |
| research/results | info | 2026-12-12T21:34:00Z | 1.1 | - |
| trial | ok | 2026-12-12T09:54:50Z | 12.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml — failed**

**1. Artifact upload rejected the path**  
`actions/upload-artifact` failed with: `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The workflow uses a relative path (`..`) to point at the store directory outside the repo checkout. GitHub Actions no longer allows `..` in artifact patterns.  
**Next step:** Change the `path` input to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; copy or symlink the store into the workspace, or set `PLAN24_STORE` to a path inside the checkout).

**2. Git push hit a race condition**  
The first push was rejected because the remote had new commits. The job’s retry loop (`git pull --rebase` then push) succeeded on the second attempt, so the commit *did* land.  
**Next step:** This is benign if the retry loop always clears it. If you want cleaner logs, add `git pull --rebase origin main` *before* the first commit, or use a lock file / concurrency gate in the workflow to serialize runs.

**3. Data download incomplete**  
Log line shows `still to fetch: {"market_days": 81, "metar_files": 68}`. The run ended with 81 market-days and 68 metar files still missing.  
**Next step:** Check the downloader’s retry/backoff logic — it may be hitting rate limits or timeouts. Add more retries or extend the job timeout so the fetch can finish in one run.

**4. Node.js 20 deprecation warning**  
`actions/upload-artifact` is running on Node 24 with a Node 20 deprecation notice. Not a failure now, but the action version (`ea165f8d…`) is old.  
**Next step:** Bump `actions/upload-artifact` to v4 (or latest) in the workflow file.

---

No other workflows or data feeds show problems. The user’s local machine isn’t visible from here; if the missing market_days/metar_files persist across runs, the issue is in the GitHub Actions environment (network, rate limits, or script logic), not the local PC.
