**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 4.2 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow’s “Runs” tab for any pending/queued runs; if none, manually trigger a run to verify it works, then confirm the cron expression in the YAML.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload error:** `actions/upload-artifact` rejects the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push rejection:** Remote had new commits; the retry logic rebased and pushed successfully, but the artifact failure likely marked the job failed.
**Next step:** Fix the artifact path to use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path inside `$GITHUB_WORKSPACE`). Re‑run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 4.3 h ago, limit 3 h)
**Likely cause:** Directly tied to problem #1 — the plan19 workflow hasn’t run, so no new data commit was made.  
**Next step:** Resolve problem #1; the data commit should resume automatically once the workflow runs.

---

**Note:** All other jobs and data feeds are healthy. No local/PC‑side issues are visible from here.
