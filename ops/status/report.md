**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 6.6 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub Actions scheduler delay, workflow file syntax error, or the runner queue was backed up.  
**Next step:** Open the workflow run history for `live20.yml` and check whether any run is *queued* or *waiting*. If none, manually trigger a run (Actions → live20.yml → “Run workflow”) to verify the workflow still works. If it runs, the scheduler will usually recover on its own.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The path uses `..`, which GitHub Actions rejects. The subsequent git commit/push sequence recovered (rebase + push succeeded), but the job status stays failed because the artifact upload step errored.  
**Next step:** Edit the workflow file (`.github/workflows/plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path without `..` — e.g. `${{ github.workspace }}/../plan24_store` or, better, write the store inside `$GITHUB_WORKSPACE` (e.g. `plan24_store`) and reference `path: plan24_store`. Re-run the workflow to confirm the upload succeeds.

---

**Note:** I cannot see your local PC. If `live20.yml`’s schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
