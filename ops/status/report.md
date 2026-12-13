**GitHub Actions Status Report — 2026-12-13 09:15 UTC**

---

### 1. `plan23.yml` — **stale** (no run for 6.4 h, schedule expects ≤3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons:  
- Workflow file has a syntax error or invalid cron expression.  
- Repository settings disable Actions or scheduled workflows.  
- Concurrency/group limits blocked the run.  
- Runner queue was full at the scheduled times.

**Suggested next step**  
Open the workflow file in the Actions tab, click “Run workflow” manually once. If it runs, check the cron syntax and repository Actions permissions. If it still doesn’t run, inspect the repository’s Actions settings (Settings → Actions → General) for “Allow scheduled workflows.”

---

### 2. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/49049749238)
**Likely cause**  
The job failed at the **artifact upload** step:  
```
Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
GitHub Actions’ `upload-artifact` action rejects paths containing `..`. The workflow then attempted a commit/push, which initially failed due to a race (remote had new commits), but the rebase+retry succeeded. The artifact upload failure is what marked the run red.

**Suggested next step**  
Edit `plan24.yml` and change the `path` input for `actions/upload-artifact` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` resolved via `realpath`). Do **not** use `..` in the pattern. Re-run the workflow to confirm the upload succeeds.

---

**Note**: I cannot see your local PC; if either workflow depends on local files or secrets not present in the runner, that would also cause failures, but the logs above point to the two issues described.
