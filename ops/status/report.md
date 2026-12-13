**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects artifact paths that use relative `..` traversal.

**Suggested next step**  
Change the `path` input to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or a workspace-relative path without `..` (e.g., `../plan24_store` is still invalid; use `${{ github.workspace }}/../plan24_store` resolved to an absolute path in a prior step).

**Note**  
The git push rejection later in the log was handled by the script’s rebase-retry logic and succeeded; the job failure comes from the artifact upload error.
