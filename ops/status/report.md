**Status Report — GitHub Actions Problems (2026-12-10)**

---

### 1. `plan19.yml` — stale (no run for 8.2 h, schedule 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s “Runs” tab for any recent queued/failed runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan23.yml` — stale (no run for 8.1 h, schedule 3 h)
**Likely cause:** Same class of issue as plan19 — scheduler or runner didn’t start the job.  
**Next step:** Same as above: inspect recent runs, then manually trigger to confirm the workflow executes.

---

### 3. `plan24.yml` — failed (run 48436742979)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which GitHub Actions no longer permits. The subsequent git push/rebase succeeded, but the job fails on the artifact upload.  
**Next step:** Edit the workflow (or the step that sets `PLAN24_STORE`) to use an absolute path or a path relative to the repository root (e.g., `${{ github.workspace }}/../plan24_store` is still `..`; move the store inside the workspace or use a symlink created in a prior step).

---

### 4. `research/data/plan19` — stale (last commit 8.3 h ago, limit 3 h)
**Likely cause:** The plan19 workflow (which should commit fresh data) hasn’t run, so no new commits land in this data directory.  
**Next step:** Fix the plan19 workflow (see #1); once it runs and commits, this data feed will update automatically. If the workflow runs but data still doesn’t commit, check the workflow’s commit/push logic for plan19.

---

**Note:** All issues are on GitHub-hosted runners; nothing here indicates a problem on your local PC.
