**Status Report**

**plan23.yml (stale — no run for 6.3 h, schedule expects ≤3 h)**  
Likely cause: the scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backed up).  
Next step: check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab; if both look correct, manually trigger a run to confirm the runner picks it up.

**plan24.yml (failed — artifact upload error)**  
Likely cause: the `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions now rejects. The data download and git commit/push succeeded, but the job fails because the artifact step errors out.  
Next step: edit the workflow to reference the store directory with an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..` traversal), then re‑run.

*Note: I cannot see your local PC; if the plan23 schedule relies on a self‑hosted runner that’s offline, that would also explain the stall.*
