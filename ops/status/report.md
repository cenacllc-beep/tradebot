**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire, or the workflow was disabled/unscheduled. Since the data commit (`research/data/plan19`) is also 5.3 h old, the workflow simply hasn’t executed.  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If the cron looks correct, manually trigger a run to confirm it works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the log:
- **Artifact upload failed:** `actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push initially rejected** (remote had new commits), but the rebase/push retry succeeded. The job still failed because the upload step errored first.  
**Next step:** Fix the artifact path — use an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` won’t work; write the store inside the workspace or use `actions/upload-artifact@v4` with a valid relative path). Re-run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 5.3 h ago, limit 3 h)
**Likely cause:** Direct consequence of `plan19.yml` not running. The data commit is produced by that workflow.  
**Next step:** Resolving problem #1 will automatically refresh this data. No separate action needed.

---

**Note:** I cannot see your local PC. If `plan19.yml`’s cron is correct and the workflow is enabled but still doesn’t run, the issue could be GitHub’s scheduler (rare) or a repository-level Actions permission setting — check the Actions “General” settings page.
