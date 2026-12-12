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
