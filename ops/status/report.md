**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 3.5 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire — either the workflow file’s cron expression is wrong, the workflow was disabled/renamed, or GitHub’s scheduler skipped it.  
**Next step:** Open the workflow file and verify the `on.schedule.cron` line; then manually trigger a run from the Actions UI to confirm it works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload failed:** `actions/upload-artifact` received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub now rejects.
- **Git push conflict:** A concurrent push caused a rejection; the retry-with-rebase succeeded, but the job had already failed from the upload step.  
**Next step:** Fix the artifact path to be a simple relative path (e.g., `plan24_store` or `../plan24_store` from the repo root) so it contains no `..`. Re-run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 3.6 h ago, limit 3 h)
**Likely cause:** This data directory is updated by `plan19.yml`. Since that workflow hasn’t run (problem 1), no new commits landed.  
**Next step:** Resolving problem 1 will automatically refresh this data. Verify after the next successful `plan19.yml` run.

---

**Note:** All other jobs and data feeds are healthy. No local PC issues are visible from here.
