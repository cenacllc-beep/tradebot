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
