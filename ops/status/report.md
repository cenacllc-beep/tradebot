**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — workflow stale (no run for 4.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled by a prior failure).  
**Next step:** Check the workflow’s “Runs” tab for any recent queued/failed runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan24.yml` — latest run failed
**Likely cause:** The `actions/upload-artifact` step received an invalid path (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects patterns containing `..`. The subsequent git commit/push/retry succeeded, but the job failed because the artifact upload step errored.  
**Next step:** Fix the `path` input in the upload-artifact step to use an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use a symlink).

---

### 3. `research/data/plan19` — data feed stale (last commit 4.2 h ago, limit 3 h)
**Likely cause:** The upstream job that writes to `research/data/plan19` hasn’t run or hasn’t committed (could be the same root cause as #1, or a separate data‑fetch job that’s stuck).  
**Next step:** Inspect the workflow that updates `research/data/plan19` (likely `plan19.yml` or a dedicated data job) — re‑run it manually and confirm it commits within the 3‑hour window.

---

**Note:** I cannot see your local PC; if any of these workflows depend on a local runner or a manual step run from your machine, that could also explain the staleness.
