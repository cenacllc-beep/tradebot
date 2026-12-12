# Backup AI status

Generated 2026-12-12 15:55 La Paz (2026-12-12T19:55:02Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 10.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)
- research/data/plan19 last committed 10.5 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.9 | 3.0 |
| plan10.yml | manual-only | 690.1 | - |
| plan11.yml | manual-only | 246.1 | - |
| plan15.yml | manual-only | 570.2 | - |
| plan16.yml | manual-only | 560.6 | - |
| plan17.yml | manual-only | 560.6 | - |
| plan18.yml | manual-only | 540.9 | - |
| plan19.yml | stale | 15.8 | 3.0 |
| plan20.yml | manual-only | 238.8 | - |
| plan21.yml | ok | 21.8 | 30.0 |
| plan22.yml | manual-only | 239.9 | - |
| plan23.yml | running | 0.5 | 3.0 |
| plan24.yml | failed | 17.4 | 30.0 |
| plan26.yml | manual-only | 73.3 | - |
| plan27.yml | running | 2.4 | - |
| plan28.yml | ok | 5.0 | 28.4 |
| plan29.yml | manual-only | 73.3 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 571.3 | - |
| probe19.yml | manual-only | 401.8 | - |
| probe22.yml | manual-only | 246.1 | - |
| probe27.yml | manual-only | 78.2 | - |
| tradebot-scan.yml | ok | 0.1 | 26.5 |
| tradebot-settle.yml | ok | 10.0 | 26.0 |
| trial-scan-backstop.yml | ok | 0.4 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T19:54:11Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-12T09:25:19Z | 10.5 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 242.8 | - |
| research/results | info | 2026-12-12T16:37:34Z | 3.3 | - |
| trial | ok | 2026-12-12T09:54:50Z | 10.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 10.5 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger isn’t firing. Common reasons: the workflow file has a syntax error in its `on.schedule` cron, the workflow was disabled in the UI, or GitHub’s scheduler missed a run.  
**Next step:** Open the workflow in the Actions tab → check “Workflow runs” for any recent “skipped” or “cancelled” entries. If none, verify the cron expression in `plan19.yml` and ensure the workflow isn’t disabled in Settings → Actions → Workflows.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which the action now rejects. The subsequent git push initially failed (remote had new commits) but succeeded after the built-in rebase retry.  
**Next step:** Edit `plan24.yml` and change the `path` input for `actions/upload-artifact` to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path inside the workspace). Do not use `..` in the pattern.

---

### 3. `research/data/plan19` — stale (last commit 10.5 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run (Problem 1), no new commits have been pushed.  
**Next step:** Fix Problem 1; the data freshness will recover automatically once `plan19.yml` runs again.

---

**Note:** I cannot see your local PC. If `plan19.yml` runs locally but not on GitHub, the issue is in the GitHub Actions environment (scheduler, permissions, or workflow file).
