**Status Report — GitHub Actions (2026-12-05 05:59 UTC)**

---

### 1. `plan23.yml` — **stale** (no run for 5.1 h; schedule expects ≤ 3 h)

**Likely cause**  
The scheduled trigger didn’t fire. Common reasons:  
- Workflow file has `on.schedule` but the cron expression is wrong or the workflow is disabled in the UI.  
- Concurrency group limits (e.g., another run stuck in “queued”).  
- GitHub Actions service delay (rare, but possible).

**Suggested next step**  
Open the Actions tab → `plan23.yml` → check “Workflow runs” for any queued/pending runs. Verify the cron syntax in the YAML and that the workflow isn’t disabled. If nothing is queued, manually trigger a run (workflow_dispatch) to confirm it executes.

---

### 2. `plan24.yml` — **failed** (run 47392879220)

**Likely cause**  
The **artifact upload step** fails with:  
```
##[error]Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'.
Relative pathing '.' and '..' is not allowed.
```
The path uses `..` which the `actions/upload-artifact` action rejects. The subsequent git commit/push succeeds (rebase + push), but the job fails because the upload step errored.

**Suggested next step**  
Edit `plan24.yml` (or the composite action it calls) and change the artifact `path` to an absolute path or a relative path **without** `..`. For example, use `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or copy the store into the workspace first. Re-run the workflow after the fix.

---

**Note** — I cannot see your local PC; if `plan23.yml`’s schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
