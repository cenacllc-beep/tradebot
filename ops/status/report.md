**plan24.yml – failed run**

**1. Artifact upload uses an invalid path**  
`actions/upload-artifact` received `path: /home/runner/work/tradebot/tradebot/../plan24_store`. GitHub Actions forbids `..` in the path pattern, so the upload step errors out and fails the job.

*Next step:* Change the workflow to use an absolute path (e.g. `${{ github.workspace }}/../plan24_store` resolved to a clean absolute path) or copy the store into `$GITHUB_WORKSPACE/plan24_store` before uploading.

**2. Git push initially rejected (race with another runner)**  
The first `git push` was rejected because the remote had new commits. The workflow’s retry loop (`git pull --rebase` then push) succeeded on the second attempt, so this is transient.

*Next step:* No code change needed; the existing retry logic handled it. If it happens often, consider adding a short random sleep before the first push to reduce collisions.

**3. Data download incomplete**  
Log shows `still to fetch: {"market_days": 80, "metar_files": 68}`. The run ended with 80 market-days and 68 metar files not yet retrieved.

*Next step:* Re-run the workflow (or wait for the next scheduled run) to pick up the remaining files. If the gap persists, check the downloader’s rate-limit handling or source availability.

**4. Node.js 20 deprecation warning**  
Only a warning; the action still runs on Node 24. No functional impact.

*Next step:* Update `actions/upload-artifact` to a newer version that supports Node 20+ when convenient.
