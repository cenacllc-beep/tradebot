**Status Report – plan24.yml (failed run)**

**1. Artifact upload failed – invalid path**  
*Log:* `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
*Cause:* The `actions/upload-artifact` step uses a path containing `..`, which GitHub Actions no longer permits.  
*Next step:* Change the `path` input to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` won’t work either; use a path inside the workspace or set `working-directory` so the path is relative without `..`).

**2. Git push initially rejected (concurrent update)**  
*Log:* `! [rejected] HEAD -> main (fetch first)` then later `Successfully rebased and updated refs/heads/main.`  
*Cause:* Another workflow or user pushed to `main` between fetch and push. The script’s retry-with-rebase logic handled it, so the commit eventually landed.  
*Next step:* No code change needed; the retry loop works. If you want cleaner logs, consider `git push --force-with-lease` after rebase, but current behaviour is acceptable.

**3. Data download incomplete**  
*Log:* `download finished; still to fetch: {"market_days": 85, "metar_files": 68}`  
*Cause:* The daily fetch didn’t retrieve all expected market-day and metar files (likely rate limits or transient source errors).  
*Next step:* Re-run the workflow (it will retry missing files). If this persists, check the data-source API quotas or add a longer back-off in the fetcher.

**4. Node.js 20 deprecation warning**  
*Log:* `Node.js 20 is deprecated… forced to run on Node.js 24`  
*Cause:* `actions/upload-artifact` pins an old Node runtime.  
*Next step:* Upgrade the action to a newer version (e.g., `actions/upload-artifact@v4`) in the workflow file.

---

**Overall:** The run failed because the artifact upload step errored; the git commit/push and data fetch mostly succeeded. Fix the artifact path and upgrade the upload action, then re-run.
