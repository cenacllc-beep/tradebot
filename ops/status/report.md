**plan24.yml – failed run**

**Likely cause**  
The `actions/upload-artifact` step failed because the path given (`/home/runner/work/tradebot/tradebot/../plan24_store`) contains `..`, which GitHub Actions no longer allows. The job also logged that 82 market-days and 68 metar-files remain to be fetched, but the immediate blocker is the artifact upload error.

**Suggested next step**  
Change the `path` input in the workflow to an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) so it contains no `..` segments. Re-run the workflow after that fix.
