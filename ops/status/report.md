**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions forbids relative paths that escape the workspace, so the upload fails and marks the job failed. The subsequent git commit/push retry logic actually succeeds (it rebases and pushes on the second attempt), but the job status is already failed because of the artifact error.

**Suggested next step**  
Change the artifact `path` in the workflow to an absolute path inside the workspace (e.g., `${{ github.workspace }}/../plan24_store` won’t work either—use a path like `/home/runner/work/tradebot/plan24_store` or create the store directory under `${{ github.workspace }}` and reference it without `..`).
