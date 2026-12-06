**GitHub Actions Status Report — 2026-12-06**

| Workflow | State | Likely Cause | Suggested Next Step |
|----------|-------|--------------|---------------------|
| `live20.yml` | Stale (6.4 h since last run, schedule expects ≤3 h) | GitHub’s scheduled trigger can drift or be delayed when runners are busy; also possible the workflow was manually disabled or the schedule cron is misconfigured. | Check the workflow’s “Runs” tab for recent executions; verify the cron schedule in the YAML; if it looks correct, manually trigger a run to confirm it still works. |
| `plan21.yml` | Stale (55.1 h since last run, schedule expects ≤30 h) | Same class of issue as `live20.yml` — scheduler drift, runner saturation, or an accidental pause/disable. | Same steps: inspect recent runs, confirm cron, manually trigger once. |
| `plan24.yml` | Failed (run 47551081509) | The `actions/upload-artifact` step failed with **“Invalid pattern … Relative pathing '.' and '..' is not allowed.”** The path `/home/runner/work/tradebot/tradebot/../plan24_store` uses `..`, which the action now rejects. The subsequent git push/rebase succeeded, but the workflow fails because the artifact upload step errored. | Edit `plan24.yml` to use an absolute or workspace-relative path (e.g., `${{ github.workspace }}/../plan24_store` or a path inside `${{ github.workspace }}`) for the `path:` input of `actions/upload-artifact`. Re-run the workflow. |

**Notes**
- No other jobs or data feeds show problems.
- The stale workflows may simply be victims of GitHub’s scheduler latency; a manual run will confirm whether the workflow logic itself is healthy.
- The `plan24.yml` fix is a one-line path change in the workflow file — no code changes required.
