**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 6.1 h, schedule expects ≤ 3 h)
**Likely cause**  
The scheduled trigger didn’t fire. Common reasons: GitHub Actions scheduler delay, workflow disabled/paused in the UI, or no available runners at the scheduled times.

**Suggested next step**  
Open the workflow in the Actions tab → check “Run workflow” button is enabled and the cron schedule is correct. If it looks fine, manually trigger one run to verify the pipeline works; the next scheduled run should resume automatically.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause**  
The `actions/upload-artifact` step fails with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The path uses `..`, which GitHub Actions rejects. The subsequent git commit/push steps run and eventually succeed (after a rebase), but the job fails because the artifact upload step errored.

**Suggested next step**  
Edit the workflow file (`.github/workflows/plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path or a path relative to the repository root (e.g., `../plan24_store` → `plan24_store` after adjusting `working-directory`, or use `${{ github.workspace }}/../plan24_store`). Re-run the workflow to confirm the upload succeeds.

---

**Note**: Your local PC isn’t visible from here; if either workflow relies on self-hosted runners on your machine, check that the runner service is running and online.
