**plan24.yml — failed**

**Likely causes**
1. **Artifact upload path uses `..`** – The `actions/upload-artifact` step receives `path: /home/runner/work/tradebot/tradebot/../plan24_store`. GitHub Actions rejects patterns containing `..` (or `.`), so the upload step errors out and fails the job.
2. **Git push race** – The first push was rejected because another run had already committed to `main`. The built-in retry logic (`git pull --rebase` + re-push) succeeded on the second attempt, so this is not the root cause of the final failure.
3. **Incomplete data fetch** – The log shows `market_days: 79` and `metar_files: 68` still pending after the download step. This is expected “tried again later” behaviour, not a hard error, but it means the store is not fully up to date.

**Suggested next step**
Fix the artifact path in the workflow file (`.github/workflows/plan24.yml`). Use an absolute path or a path relative to the repository root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without the `..` inside the pattern). Once the upload step accepts the path, the job should pass (the git retry logic already handles the push race).
