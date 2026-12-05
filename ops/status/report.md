**Status report – plan24.yml (failed)**  

**Problem**  
The `actions/upload-artifact` step fails with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`

**Likely cause**  
The workflow sets `PLAN24_STORE` to a path that contains `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`). The upload-artifact action rejects any pattern using `..` or `.`.

**Suggested next step**  
Change the store path to an absolute path without `..` (e.g., `/home/runner/work/plan24_store` or a subdirectory of `${{ github.workspace }}`). Update the `PLAN24_STORE` env var in the workflow file accordingly.

---

**Note**  
The git push rejection (`fetch first`) is handled by the script’s rebase-and-retry logic and succeeds afterward; it is not the cause of the workflow failure. No other jobs or data feeds are affected.
