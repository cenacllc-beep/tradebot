**Status Report — plan24.yml (failed)**

**Problem**  
The `actions/upload-artifact` step failed with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`

**Likely cause**  
The workflow passes a path containing `..` to `actions/upload-artifact`. GitHub Actions rejects any `path` value that uses `..` (or `.`) for security reasons. The store directory lives one level above the repository checkout (`../plan24_store`), so the relative path triggers the error.

**Suggested next step**  
Change the `path` input to an absolute path (e.g., `/home/runner/work/tradebot/plan24_store`) or move/copy the store contents into a subdirectory of the workspace (e.g., `${{ github.workspace }}/plan24_store`) before uploading. The rest of the job (data fetch, commit, rebase, push) succeeded, so only the artifact-upload step needs fixing.
