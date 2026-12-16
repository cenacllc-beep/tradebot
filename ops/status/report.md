**Status Report – GitHub Actions (2026-12-16 15:23 UTC)**

| Problem | Likely Cause | Suggested Next Step |
|---------|--------------|---------------------|
| `plan19.yml` workflow stale – no run for 3.6 h (schedule allows 3.0 h) | Scheduled trigger didn’t fire (cron missed, runner busy, or workflow disabled). | Open the **Actions** tab for `plan19.yml` and check the last scheduled run – look for “skipped”, “failed”, or “queued” status. If the workflow uses a self‑hosted runner on your PC, verify that machine is online and the runner service is running. |
| `research/data/plan19` data stale – last commit 4.0 h ago (limit 3 h) | Data commit is produced by the `plan19.yml` run; since the workflow hasn’t run, no new commit was pushed. | Fix the workflow run above; the data feed should update automatically on the next successful run. If the data is pushed from a local script on your PC, ensure that script ran and pushed successfully. |

*No other jobs or data feeds show problems. The user’s PC is not visible from here; if either workflow or data push runs on a self‑hosted runner or local script, confirm that environment is healthy.*
