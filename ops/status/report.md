**plan24.yml – failed run**

**1. Artifact upload failed**  
`actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because it contains `..`. GitHub Actions no longer allows relative paths with `..` in the `path` input.  
*Next step:* Change the workflow to use an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) or copy the store into the workspace before uploading.

**2. Git push race condition (recovered)**  
The first push was rejected because another process had already pushed to `main`. The workflow’s retry loop (`git pull --rebase` then push) succeeded on the second attempt, so the commit landed.  
*Next step:* No immediate fix needed—the retry logic worked. If this happens often, consider adding a short random sleep before the first push or using a dedicated branch/PR instead of pushing straight to `main`.

**3. Incomplete data download**  
Log shows `download finished; still to fetch: {"market_days": 82, "metar_files": 68}`. The run ended with 82 market-days and 68 metar files still missing.  
*Next step:* Investigate why those items weren’t fetched (rate limits, source availability, or logic bug in the downloader). Re-run the workflow after the fix; the missing data should be picked up on the next scheduled run.

**4. Node.js 20 deprecation warning**  
Only a warning; the action runs on Node 24. No action required unless you pin the action version.

No other jobs or feeds are affected. The user’s local machine is not visible from here; if the downloader needs local credentials or network access, that would need to be checked on the PC.
