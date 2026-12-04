**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects artifact patterns with relative `..` pathing, so the upload step errors out and fails the job. The subsequent git commit/push/rebase sequence actually succeeds, but the job is already marked failed.

**Suggested next step**  
Change the `path` input in the workflow to an absolute path without `..` (e.g., `/home/runner/work/tradebot/plan24_store` or `${{ github.workspace }}/../plan24_store` resolved to an absolute path) so the artifact upload passes.
