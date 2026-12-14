**plan24.yml – failed run**

**1. Artifact upload failed**  
*Log:* `##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
*Cause:* The `actions/upload-artifact` step was given a path containing `..`, which GitHub Actions no longer permits.  
*Next step:* Change the `path` input to an absolute path (e.g. `${{ github.workspace }}/../plan24_store` won’t work either—use a path inside the workspace or set `PLAN24_STORE` to a subdirectory of the workspace).

**2. Git push rejected on first try**  
*Log:* `! [rejected] HEAD -> main (fetch first)` followed by a successful rebase and push on retry.  
*Cause:* Another job or run pushed to `main` between the time this run fetched the repo and when it tried to push. The script’s retry loop handled it, so the commit eventually landed.  
*Next step:* No code change needed—the retry logic worked. If you want to avoid the noise, ensure only one scheduled run writes to `main` at a time (e.g. add `concurrency` to the workflow).

**Note:** The workflow shows “failed” because the artifact-upload step errored; the later git commit/push succeeded after retry. Fix the artifact path and the run should go green.
