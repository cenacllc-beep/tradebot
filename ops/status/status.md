# Backup AI status

Generated 2026-12-11 21:03 La Paz (2026-12-12T01:03:48Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 9.6 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48699767250)
- research/data/plan19 last committed 9.6 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.5 | 3.0 |
| plan10.yml | manual-only | 671.3 | - |
| plan11.yml | manual-only | 227.2 | - |
| plan15.yml | manual-only | 551.3 | - |
| plan16.yml | manual-only | 541.8 | - |
| plan17.yml | manual-only | 541.7 | - |
| plan18.yml | manual-only | 522.1 | - |
| plan19.yml | stale | 14.9 | 3.0 |
| plan20.yml | manual-only | 219.9 | - |
| plan21.yml | ok | 2.9 | 30.0 |
| plan22.yml | manual-only | 221.1 | - |
| plan23.yml | running | 4.2 | 3.0 |
| plan24.yml | failed | 22.4 | 30.0 |
| plan26.yml | manual-only | 54.5 | - |
| plan27.yml | running | 3.6 | - |
| plan28.yml | ok | 9.7 | 28.4 |
| plan29.yml | manual-only | 54.4 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 552.5 | - |
| probe19.yml | manual-only | 382.9 | - |
| probe22.yml | manual-only | 227.3 | - |
| probe27.yml | manual-only | 59.4 | - |
| tradebot-scan.yml | ok | 4.0 | 26.5 |
| tradebot-settle.yml | ok | 15.6 | 26.0 |
| trial-scan-backstop.yml | ok | 4.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T01:03:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-11T15:25:19Z | 9.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 223.9 | - |
| research/results | info | 2026-12-11T21:15:44Z | 3.8 | - |
| trial | ok | 2026-12-11T09:25:58Z | 15.6 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 9.6 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: cron syntax error in the workflow, GitHub Actions scheduler delay, or the workflow was disabled/edited recently.  
**Next step:** Open the workflow file (`.github/workflows/plan19.yml`) and verify the `on.schedule.cron` line. Then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which the action now rejects. The subsequent git commit/push actually succeeded after a rebase, but the job was marked failed because the upload step errored.  
**Next step:** Edit the workflow to use an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` → `${{ github.workspace }}/plan24_store` or move the store inside the repo). Re-run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 9.6 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — if `plan19.yml` doesn’t run, it can’t commit fresh data.  
**Next step:** Fix Problem 1; the data freshness will recover automatically on the next successful run.

---

**Note:** I cannot see your local PC. If the `plan19.yml` cron looks correct and manual runs work, the issue may be on GitHub’s scheduler side — check the Actions “Run workflow” button or GitHub status page.
