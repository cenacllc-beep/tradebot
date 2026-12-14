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
