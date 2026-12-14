# Backup AI status

Generated 2026-12-14 01:52 La Paz (2026-12-14T05:52:05Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 1
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49188286051)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.0 | 3.0 |
| plan10.yml | manual-only | 724.1 | - |
| plan11.yml | manual-only | 280.0 | - |
| plan15.yml | manual-only | 604.1 | - |
| plan16.yml | manual-only | 594.5 | - |
| plan17.yml | manual-only | 594.5 | - |
| plan18.yml | manual-only | 574.9 | - |
| plan19.yml | running | 5.0 | 3.0 |
| plan20.yml | manual-only | 272.8 | - |
| plan21.yml | ok | 9.8 | 30.0 |
| plan22.yml | manual-only | 273.9 | - |
| plan23.yml | running | 1.8 | 3.0 |
| plan24.yml | failed | 4.9 | 30.0 |
| plan26.yml | manual-only | 107.2 | - |
| plan27.yml | running | 1.2 | - |
| plan28.yml | ok | 16.3 | 28.4 |
| plan29.yml | manual-only | 107.2 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 605.3 | - |
| probe19.yml | manual-only | 435.8 | - |
| probe22.yml | manual-only | 280.1 | - |
| probe27.yml | manual-only | 112.2 | - |
| tradebot-scan.yml | ok | 10.6 | 26.5 |
| tradebot-settle.yml | ok | 22.1 | 26.0 |
| trial-scan-backstop.yml | ok | 10.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T05:34:49Z | 0.3 | 6 |
| research/data/plan19 | ok | 2026-12-14T05:25:20Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 276.7 | - |
| research/results | info | 2026-12-14T04:08:15Z | 1.7 | - |
| trial | ok | 2026-12-13T07:44:12Z | 22.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**plan24.yml — failed**

**Likely causes**
1. **Artifact upload path uses `..`** – The `actions/upload-artifact` step receives `path: /home/runner/work/tradebot/tradebot/../plan24_store`. GitHub Actions rejects patterns containing `..` (or `.`), so the upload step errors out and fails the job.
2. **Git push race** – The first push was rejected because another run had already committed to `main`. The built-in retry logic (`git pull --rebase` + re-push) succeeded on the second attempt, so this is not the root cause of the final failure.
3. **Incomplete data fetch** – The log shows `market_days: 79` and `metar_files: 68` still pending after the download step. This is expected “tried again later” behaviour, not a hard error, but it means the store is not fully up to date.

**Suggested next step**
Fix the artifact path in the workflow file (`.github/workflows/plan24.yml`). Use an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without the `..` inside the pattern). Once the upload step accepts the path, the job should pass (the git retry logic already handles the push race).
