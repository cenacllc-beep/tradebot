**Status Report — 2026-12-10 14:11 UTC**

---

### 1. `plan19.yml` — stale (no run for 4.8 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled by mistake).  
**Next step:** Check the workflow’s “Runs” tab for any pending/queued runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:  
- **Artifact upload failed** — the path `/home/runner/work/tradebot/tradebot/../plan24_store` uses `..`, which GitHub Actions no longer allows.  
- **Git push initially rejected** (concurrent push), but the rebase/retry succeeded; the workflow still marked failed because the upload step errored.  
**Next step:** Fix the artifact path to be relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..`), then re‑run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 4.8 h ago, limit 3 h)
**Likely cause:** The plan19 workflow that commits fresh data hasn’t run (same root cause as #1).  
**Next step:** Once the plan19 workflow runs successfully (see #1), the data commit will update automatically. No separate action needed.

---

**Note:** I cannot see your local PC; if the plan19 schedule relies on a local trigger or a self‑hosted runner that’s offline, that would also explain the stall.
