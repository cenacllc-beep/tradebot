**plan24.yml – failed**

**Likely cause**  
The `actions/upload-artifact` step uses a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). GitHub Actions now rejects artifact patterns with relative `..` pathing, so the upload step errors out and fails the job. The subsequent git commit/push steps run but the job has already failed.

**Suggested next step**  
The fix requires changing the `path:` value in the workflow YAML to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path without `..`). However, workflow files are frozen per project rules, so this cannot be changed here. A human reviewer must decide whether to make an exception or adjust the store location.
