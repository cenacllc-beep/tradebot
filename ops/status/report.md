**plan23.yml (stale — no run for 4.6 h, schedule expects ≤3 h)**  
Likely cause: the scheduled trigger didn’t fire (cron syntax error, workflow disabled, or GitHub’s scheduler was delayed).  
Next step: open the workflow file, verify the `on.schedule.cron` expression is correct and the workflow is enabled; then check the “Actions” tab for any queued runs or scheduler notices.

**plan24.yml (failed — artifact upload error)**  
Likely cause: the `upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects.  
Next step: edit the workflow YAML so the `path:` value points to a directory inside the workspace (e.g., `plan24_store` or `${{ github.workspace }}/plan24_store`) instead of traversing upward with `..`.

*Note: I cannot see your local PC; if the schedule relies on a self-hosted runner that’s offline, that would also explain the stale run.*
