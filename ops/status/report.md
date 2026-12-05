**Status Report — GitHub Actions Jobs**

---

### 1. `live20.yml` — **stale** (no run for 7.8 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler latency, a recent workflow edit that reset the schedule, or the workflow file being temporarily disabled.  
**Next step:** Open the workflow run history in the Actions tab; if the last run is >3 h ago, manually trigger a run (Run workflow button) to verify it still works. If it runs fine, the scheduler will usually catch up on its own.

---

### 2. `plan21.yml` — **stale** (no run for 41.4 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduled trigger missed its window. The longer gap suggests it may have been missed for more than one cycle.  
**Next step:** Check the workflow’s last successful run timestamp. If it’s >30 h old, manually trigger a run. If that succeeds, monitor the next scheduled cycle; if it misses again, inspect the workflow’s `on.schedule` cron expression for correctness.

---

### 3. `plan24.yml` — **failed** (latest run error)
**Likely cause:** The `actions/upload-artifact` step failed with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which GitHub Actions rejects. The subsequent git commit/push succeeded after a rebase, but the job status remains failed because the artifact upload step errored.  
**Next step:** Edit the workflow (or the composite action it calls) to use an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` is still invalid — move the store inside the workspace or use `${{ runner.temp }}/plan24_store`). Re-run the workflow after the fix.

---

**Note:** All three issues are on GitHub-hosted runners; nothing here indicates a problem on your local PC.
