**plan24.yml – failed run**

1. **Artifact upload uses an invalid path**  
   `actions/upload-artifact` received `path: /home/runner/work/tradebot/tradebot/../plan24_store`. The `..` component is rejected by the action (“Relative pathing '.' and '..' is not allowed”).  
   *Next step:* Change the workflow to use an absolute path (e.g. `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) or copy the store into the workspace before uploading.

2. **Git push initially rejected (concurrent update)**  
   The first `git push` failed because another job had already pushed to `main`. The built-in retry loop (`git pull --rebase` then push) succeeded on the second attempt, so this is a transient race, not a permanent error.  
   *Next step:* No code change needed; the retry logic handled it. If races become frequent, consider serialising the commit/push step or using a dedicated branch.

3. **Data download incomplete**  
   Log shows `still to fetch: {"market_days": 82, "metar_files": 68}`. The run ended with missing market-day and metar files.  
   *Next step:* Investigate why the fetcher stopped early (rate limits, timeouts, source changes). Re-run the workflow; if the gap persists, check the fetcher script’s error handling and pagination logic.

**Note:** The git push recovery happened on the runner; no action is required on your local machine.
