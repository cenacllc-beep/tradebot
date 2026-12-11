**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 8.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backlog).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two errors in the log:
- **Artifact upload:** `actions/upload-artifact` rejects the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push rejection:** Remote had new commits; the retry logic rebased and pushed successfully, but the job still failed due to the artifact error.  
**Next step:** Fix the artifact path to be a relative path without `..` (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path). Re‑run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 8.7 h ago, limit 3 h)
**Likely cause:** Directly tied to problem #1 — the plan19 workflow hasn’t run, so no new data commits.  
**Next step:** Resolve problem #1; the data freshness will recover automatically once plan19 runs on schedule.

---

**Note:** I cannot see your local PC. If the plan19 schedule depends on a local trigger (e.g., a machine that must be online), verify that machine is running and authenticated.
