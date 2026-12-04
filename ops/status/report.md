**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s “Runs” tab for any pending/queued runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan23.yml` — scheduled but never run
**Likely cause:** New workflow file not yet picked up by GitHub, or the cron expression is invalid/points to a future time.  
**Next step:** Open the file, confirm the `on.schedule.cron` syntax, then push a trivial change (or use “Run workflow”) to force the first execution.

---

### 3. `plan24.yml` — latest run failed
**Likely cause:** The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects. The log shows the artifact upload error, then the job continues to commit/push but the run is marked failed because the upload step errored.  
**Next step:** In the workflow, change the artifact `path` to an absolute path inside the workspace (e.g., `${{ github.workspace }}/../plan24_store` or a path under `${{ runner.temp }}`) so it contains no `..`.

---

### 4. `research/data/plan19` — data stale (last commit 5.3 h ago, limit 3 h)
**Likely cause:** The plan19 workflow (which should refresh this data) hasn’t run in 5.3 h (see problem 1), so no new commit was made.  
**Next step:** Fix problem 1; once plan19 runs successfully it will commit fresh data and clear this staleness.

---

**Note:** I cannot see your local machine. If any of the above workflows depend on local scripts or secrets that only exist on your PC, you’ll need to verify those separately.
