**Status Report**

**1. plan23.yml — stale (no run for 7 h, schedule expects ≤3 h)**  
*Likely cause*: The scheduled trigger didn’t fire — common reasons are a paused workflow, a concurrency limit blocking new runs, or the GitHub Actions scheduler being delayed.  
*Next step*: Open the workflow in the Actions tab, check “Run workflow” → “Run workflow” manually once. If it runs, the schedule is intact; if not, verify the workflow file isn’t disabled and that no `concurrency` group is starving it.

**2. plan24.yml — failed (latest run error)**  
*Likely cause*: The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub now rejects. The step fails, so the job ends with an error even though the later git commit/push succeeds.  
*Next step*: In the workflow file, change the artifact `path` to an absolute path without `..` (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside `${{ github.workspace }}`). Re-run the workflow to confirm the upload succeeds.

*Note*: I cannot see your local PC; if plan23’s schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
