# Backup AI status

Generated 2026-12-13 01:49 La Paz (2026-12-13T05:49:00Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 3.7 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)
- research/data/plan19 last committed 3.7 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.0 | 3.0 |
| plan10.yml | manual-only | 700.0 | - |
| plan11.yml | manual-only | 255.9 | - |
| plan15.yml | manual-only | 580.1 | - |
| plan16.yml | manual-only | 570.5 | - |
| plan17.yml | manual-only | 570.5 | - |
| plan18.yml | manual-only | 550.8 | - |
| plan19.yml | stale | 9.2 | 3.0 |
| plan20.yml | manual-only | 248.7 | - |
| plan21.yml | ok | 8.9 | 30.0 |
| plan22.yml | manual-only | 249.8 | - |
| plan23.yml | running | 3.0 | 3.0 |
| plan24.yml | failed | 4.6 | 30.0 |
| plan26.yml | manual-only | 83.2 | - |
| plan27.yml | running | 2.3 | - |
| plan28.yml | ok | 14.9 | 28.4 |
| plan29.yml | manual-only | 83.2 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 581.2 | - |
| probe19.yml | manual-only | 411.7 | - |
| probe22.yml | manual-only | 256.0 | - |
| probe27.yml | manual-only | 88.1 | - |
| tradebot-scan.yml | ok | 9.9 | 26.5 |
| tradebot-settle.yml | ok | 19.9 | 26.0 |
| trial-scan-backstop.yml | ok | 10.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-13T05:48:08Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-13T02:05:26Z | 3.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 252.7 | - |
| research/results | info | 2026-12-13T02:32:21Z | 3.3 | - |
| trial | ok | 2026-12-12T09:54:50Z | 19.9 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 3.7 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire — possibly the workflow is disabled, the cron expression is wrong, or GitHub’s scheduler skipped it.  
**Next step:** Open the workflow file and verify it’s enabled and the `on.schedule.cron` is correct. If it looks fine, manually trigger a run from the Actions tab to unblock the data feed.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which the action now rejects. The git push initially failed (race with another commit) but succeeded after rebase — the artifact upload error is the real blocker.  
**Next step:** Change the `path` input in the upload-artifact step to an absolute path or a path relative to the repository root (e.g., `plan24_store` after copying it into the workspace). Do not use `..`.

---

### 3. `research/data/plan19` — stale (last commit 3.7 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem 1 — the plan19 workflow hasn’t run, so it hasn’t committed fresh data.  
**Next step:** Fix problem 1; the data freshness will recover automatically on the next successful run.

---

**Note:** I cannot see your local PC. If the plan19 workflow is manually triggered from your machine, check that your scheduler/cron is still active.
