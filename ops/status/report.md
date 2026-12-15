**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.8 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire. Common reasons: the workflow file was edited and not re‑enabled, the repository’s Actions permissions were changed, or GitHub’s scheduler skipped a run.  
**Next step:** Open the workflow run history for `plan19.yml`; if the last run is >3 h ago, manually trigger it once (Actions → plan19.yml → Run workflow) to verify it executes. If it runs, the scheduler should resume.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload step failed** with `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.` The `path` input for `actions/upload-artifact` uses a relative `..` path, which the action now rejects.
- **Git push initially rejected** due to a concurrent push (another job/commit updated `main` between fetch and push). The retry logic rebased and pushed successfully, but the job had already failed because the artifact step errored.

**Next step:** Fix the artifact path in `plan24.yml` — use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or set `PLAN24_STORE` to a path inside the workspace). After fixing, re‑run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 6.1 h ago, limit 3 h)
**Likely cause:** This data directory is updated by `plan19.yml`. Since that workflow hasn’t run (problem 1), no new commits have been pushed.  
**Next step:** Resolving problem 1 will automatically refresh this data. No separate action needed.

---

**Note:** Your local PC isn’t visible from here. If the scheduled runs depend on a self‑hosted runner that’s offline, that would also explain the staleness — check the runner status in Settings → Actions → Runners.
