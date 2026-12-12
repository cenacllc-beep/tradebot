**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 10.5 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger isn’t firing. Common reasons: the workflow file has a syntax error in its `on.schedule` cron, the workflow was disabled in the UI, or GitHub’s scheduler missed a run.  
**Next step:** Open the workflow in the Actions tab → check “Workflow runs” for any recent “skipped” or “cancelled” entries. If none, verify the cron expression in `plan19.yml` and ensure the workflow isn’t disabled in Settings → Actions → Workflows.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The artifact path uses `..`, which the action now rejects. The subsequent git push initially failed (remote had new commits) but succeeded after the built-in rebase retry.  
**Next step:** Edit `plan24.yml` and change the `path` input for `actions/upload-artifact` to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path inside the workspace). Do not use `..` in the pattern.

---

### 3. `research/data/plan19` — stale (last commit 10.5 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run (Problem 1), no new commits have been pushed.  
**Next step:** Fix Problem 1; the data freshness will recover automatically once `plan19.yml` runs again.

---

**Note:** I cannot see your local PC. If `plan19.yml` runs locally but not on GitHub, the issue is in the GitHub Actions environment (scheduler, permissions, or workflow file).
