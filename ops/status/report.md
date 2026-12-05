**Status Report — GitHub Actions Jobs**

---

### 1. `plan21.yml` — **stale** (no run for 38.4 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler can be delayed, the workflow file’s `on.schedule` cron may be mis-specified, or the workflow was disabled/edited without a new commit to re-register it.  
**Next step:** Open the workflow file, verify the cron expression, and push a no-op commit (e.g., update a comment) to force re-registration. Then watch the next scheduled window.

---

### 2. `plan23.yml` — **stale** (no run for 6.4 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler delay, cron typo, or workflow not re-registered after a change.  
**Next step:** Check the cron in `plan23.yml`, push a trivial commit to re-register, and confirm the next run appears in the Actions tab.

---

### 3. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)
**Likely cause:** The **artifact upload step** failed with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The job then proceeded to commit and push (which succeeded after a rebase), but the failed upload step marks the whole run as failed.  
**Next step:** In `plan24.yml`, change the `actions/upload-artifact` `path` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` after copying the store there, or `${{ github.workspace }}/../plan24_store` is still invalid — use a step to copy the store into `$GITHUB_WORKSPACE/plan24_store` first). Re-run the workflow.

---

**Note:** I cannot see your local PC. If the scheduled workflows (plan21, plan23) still don’t run after re-registration, check whether the repository’s Actions settings allow scheduled workflows and whether the default branch is correct.
