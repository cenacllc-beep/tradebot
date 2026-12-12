**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — workflow stale (no run for 7 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If the cron is correct, manually trigger a run to confirm it executes.

---

### 2. `plan24.yml` — latest run failed
**Likely cause:** Two issues in the log:
- **Artifact upload error:** `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'` — the `actions/upload-artifact` step uses a relative path with `..`, which GitHub Actions forbids.
- **Git push race:** The push was initially rejected because the remote had new commits; the subsequent rebase + push succeeded, but the job had already failed due to the upload error.

**Next step:** Fix the artifact path to be an absolute path or a path relative to the workspace root (e.g., `${{ github.workspace }}/../plan24_store` won’t work; use a path inside the workspace or set `working-directory` so the path is valid). Re‑run the workflow after the fix.

---

### 3. `research/data/plan19` — data stale (last commit 7 h ago, limit 3 h)
**Likely cause:** The job that commits fresh data (likely the same `plan19.yml` workflow) hasn’t run, so no new data was pushed.  
**Next step:** Once `plan19.yml` runs successfully (see #1), it should commit updated data and clear this staleness. Verify the workflow’s commit/push step targets `research/data/plan19`.

---

**Note:** All diagnostics are based on the GitHub Actions logs and JSON you provided. I cannot see your local PC; if the scheduled runs depend on a local trigger or self‑hosted runner, check that machine’s connectivity and runner status.
