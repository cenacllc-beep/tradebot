**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 12.7 h, schedule expects ≤ 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire, or the workflow was disabled/paused.  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. If the cron looks correct, trigger a manual run to verify it executes.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** Two issues in the same run:
1. **Artifact upload failed** — `actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
2. **Git push rejected** — remote had new commits; the retry logic rebased and pushed successfully, but the job had already failed on the artifact step.

**Next step:** Fix the artifact path to be a simple relative path (e.g., `plan24_store` or `../plan24_store` from the repo root) without `..` traversal. After that, re-run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 13.0 h ago, limit 3 h)
**Likely cause:** Directly tied to Problem 1 — the plan19 workflow that updates this data hasn’t run.  
**Next step:** Resolve Problem 1; the data commit should resume automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the cron schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
