**Status Report — GitHub Actions (2026-12-14T03:37Z)**

---

### 1. `plan23.yml` — **stale** (no run for 10.1 h, schedule expects ≤3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons:  
- Workflow file has a syntax error or invalid cron expression.  
- Concurrency/group limits are blocking new runs.  
- The repository’s Actions minutes/quota are exhausted (unlikely for a small project).  
- The workflow was manually disabled or the `on.schedule` block was removed.

**Next step**  
Open the workflow file (`.github/workflows/plan23.yml`) and verify the `on.schedule` cron line is present and valid. Then check the **Actions → plan23** page for any “queued” or “waiting” runs. If nothing is queued, manually trigger a run (Run workflow button) to confirm the scheduler works.

---

### 2. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)
**Likely cause**  
The job failed at the **upload-artifact** step:
```
##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The artifact path uses `..`, which GitHub Actions no longer accepts. The subsequent git push/retry succeeded, but the job status stays “failed” because the artifact upload step errored.

**Next step**  
Edit `.github/workflows/plan24.yml` and change the `path:` input of the `actions/upload-artifact` step to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace). Do **not** use `..`. Re-run the workflow.

---

**Note** — I cannot see your local PC. If `plan23.yml`’s scheduler works when manually triggered but still doesn’t run on cron, the issue is server-side (GitHub Actions scheduler). If the manual trigger also fails, the problem is in the workflow file itself.
