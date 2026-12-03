**Status Report**

**1. plan24.yml — latest run failed**  
**Likely cause:** The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects artifact paths with relative traversal. The upload step errors out, which marks the job failed even though the later commit/push succeeds after a rebase.  
**Next step:** Edit the workflow to use an absolute path or a path relative to the workspace root (e.g., `${{ github.workspace }}/../plan24_store` or move the store inside the workspace).

**2. plan23.yml — scheduled but has never run**  
**Likely cause:** The schedule trigger may be misconfigured (wrong cron syntax, timezone assumption, or the workflow file isn’t on the default branch), or the schedule simply hasn’t fired yet.  
**Next step:** Check the workflow’s `on.schedule.cron` value and confirm the file is on `main`. If the cron looks correct, wait for the next scheduled time or trigger a manual run to verify it works.

**Note:** I cannot see your local PC; if plan23.yml was only added locally and not pushed, it will never run on GitHub.
