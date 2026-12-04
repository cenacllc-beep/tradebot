**GitHub Actions Status Report**

**plan23.yml — stale (no run for 4.8 h, schedule expects 3 h)**  
*Likely cause:* The scheduled trigger (cron) didn’t fire — possibly a syntax error in the cron expression, the workflow file was disabled, or GitHub’s scheduler was delayed.  
*Next step:* Open the workflow file, verify the `on.schedule.cron` line is correct and the workflow is enabled; then check the “Actions” tab for any queued runs or service incidents.

**plan24.yml — failed (artifact upload error)**  
*Likely cause:* The `upload-artifact` step uses a path containing `../plan24_store`, which points outside the runner’s workspace. GitHub Actions forbids `..` in artifact paths.  
*Next step:* Edit the workflow so the artifact path stays inside the workspace (e.g., `plan24_store` or `${{ github.workspace }}/plan24_store`) and re-run.

*Note:* I cannot see your local PC; if either workflow depends on local files or secrets, you’ll need to verify those separately.
