# Backup AI status

Generated 2026-12-13 20:07 La Paz (2026-12-14T00:07:07Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 9.7 h (schedule allows 3.0 h)
- plan23.yml: no run for 6.6 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)
- research/data/plan19 last committed 9.7 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.5 | 3.0 |
| plan10.yml | manual-only | 718.4 | - |
| plan11.yml | manual-only | 274.2 | - |
| plan15.yml | manual-only | 598.4 | - |
| plan16.yml | manual-only | 588.8 | - |
| plan17.yml | manual-only | 588.8 | - |
| plan18.yml | manual-only | 569.1 | - |
| plan19.yml | stale | 15.0 | 3.0 |
| plan20.yml | manual-only | 267.0 | - |
| plan21.yml | ok | 4.0 | 30.0 |
| plan22.yml | manual-only | 268.1 | - |
| plan23.yml | stale | 6.6 | 3.0 |
| plan24.yml | failed | 22.9 | 30.0 |
| plan26.yml | manual-only | 101.5 | - |
| plan27.yml | running | 0.5 | - |
| plan28.yml | ok | 10.5 | 28.4 |
| plan29.yml | manual-only | 101.5 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 599.5 | - |
| probe19.yml | manual-only | 430.0 | - |
| probe22.yml | manual-only | 274.3 | - |
| probe27.yml | manual-only | 106.4 | - |
| tradebot-scan.yml | ok | 4.8 | 26.5 |
| tradebot-settle.yml | ok | 16.4 | 26.0 |
| trial-scan-backstop.yml | ok | 5.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-14T00:06:35Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-13T14:25:22Z | 9.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 271.0 | - |
| research/results | info | 2026-12-13T22:22:27Z | 1.7 | - |
| trial | ok | 2026-12-13T07:44:12Z | 16.4 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 9.7 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑config, GitHub Actions delay, or runner queue backlog).  
**Next step:** Check the workflow’s `on.schedule` cron expression and recent workflow‑run history in the Actions UI. If the cron looks correct, manually trigger a run to unblock the data feed.

---

### 2. `plan23.yml` — stale (no run for 6.6 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan19 — scheduled trigger not executing.  
**Next step:** Verify the cron schedule and manually dispatch a run. Compare the two workflow files for any shared mis‑configuration.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub now rejects. The step fails, so the job fails even though the later git commit/push/rebase succeeded.  
**Next step:** In the workflow file, change the artifact `path` to an absolute path inside the workspace (e.g. `${{ github.workspace }}/../plan24_store` or a path under `${{ runner.temp }}`). Do not use `..` in the pattern.

---

### 4. `research/data/plan19` — stale (last commit 9.7 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commits are produced.  
**Next step:** Fix the plan19 schedule (see #1); the data freshness will recover automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the scheduled runs are being triggered from a local machine (e.g., via `act` or a self‑hosted runner), the problem could be on that machine (offline, clock drift, [REDACTED] Otherwise, the issues are entirely in GitHub Actions configuration.
