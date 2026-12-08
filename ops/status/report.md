**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — *stale* (no run for 105 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (cron) isn’t firing. Common reasons:  
- Cron syntax error in the workflow file.  
- Workflow was disabled manually or via API.  
- Repository settings block scheduled workflows (e.g., “Allow GitHub Actions” unchecked, or fork policy).  
- GitHub’s scheduler delayed/skipped runs (rare but possible).

**Suggested next step**  
Open the workflow file (`.github/workflows/plan21.yml`) and verify the `on.schedule.cron` expression. Then check the Actions tab → “Workflow runs” → “plan21.yml” → “Run workflow” button: if it’s missing, the workflow is disabled or the repo settings block schedules. Re-enable or fix the cron, then trigger a manual run to confirm.

---

### 2. `plan24.yml` — *failed* (latest run error)

**Likely cause**  
The `actions/upload-artifact` step failed with:  
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```  
The artifact path uses `..`, which GitHub Actions rejects. The subsequent git commit/push steps ran and eventually succeeded (after a rebase), but the job failed because the upload step errored.

**Suggested next step**  
Edit `.github/workflows/plan24.yml` and change the `path:` input for `actions/upload-artifact` to an absolute path without `..` (e.g., `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or a path inside `$GITHUB_WORKSPACE`). Re-run the workflow.

---

**Note** — I cannot see your local PC; if either workflow depends on local files or secrets not present in the runner, that would also cause failures, but the logs above point to the two issues described.
