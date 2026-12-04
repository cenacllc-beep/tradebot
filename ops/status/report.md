**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions rejects patterns with relative `..` pathing, so the upload step errors out and fails the job. The subsequent git commit/push step still runs and succeeds, but the workflow is marked failed because of the upload error.

**Suggested next step**  
The fix requires changing the `path:` value in the workflow file (e.g., to an absolute path or a workspace-relative path without `..`). Since workflow files are frozen per your rules, I cannot propose that edit. A maintainer will need to update `plan24.yml` to use a valid artifact path.
