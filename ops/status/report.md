**plan24.yml — failed**

**1. Artifact upload rejected the path**  
`actions/upload-artifact` failed with: `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The workflow uses a relative path (`..`) to point at the store directory outside the repo checkout. GitHub Actions no longer allows `..` in artifact patterns.  
**Next step:** Change the `path` input to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; copy or symlink the store into the workspace, or set `PLAN24_STORE` to a path inside the checkout).

**2. Git push hit a race condition**  
The first push was rejected because the remote had new commits. The job’s retry loop (`git pull --rebase` then push) succeeded on the second attempt, so the commit *did* land.  
**Next step:** This is benign if the retry loop always clears it. If you want cleaner logs, add `git pull --rebase origin main` *before* the first commit, or use a lock file / concurrency gate in the workflow to serialize runs.

**3. Data download incomplete**  
Log line shows `still to fetch: {"market_days": 81, "metar_files": 68}`. The run ended with 81 market-days and 68 metar files still missing.  
**Next step:** Check the downloader’s retry/backoff logic — it may be hitting rate limits or timeouts. Add more retries or extend the job timeout so the fetch can finish in one run.

**4. Node.js 20 deprecation warning**  
`actions/upload-artifact` is running on Node 24 with a Node 20 deprecation notice. Not a failure now, but the action version (`ea165f8d…`) is old.  
**Next step:** Bump `actions/upload-artifact` to v4 (or latest) in the workflow file.

---

No other workflows or data feeds show problems. The user’s local machine isn’t visible from here; if the missing market_days/metar_files persist across runs, the issue is in the GitHub Actions environment (network, rate limits, or script logic), not the local PC.
