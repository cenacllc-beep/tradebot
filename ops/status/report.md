**Status Report — 2026-12-10**

### 1. `plan19.yml` — stale (no run for 9.4 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions scheduler delay, mis‑cron, or workflow disabled).  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then manually trigger a run from the Actions UI to confirm it executes.

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — the action rejects `..` relative paths.  
**Next step:** Edit the workflow to use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) for the `path` input of `actions/upload-artifact`.

### 3. `research/data/plan19` — stale (last commit 9.4 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem 1 — the plan19 workflow hasn’t run, so no new data commits.  
**Next step:** Fix problem 1; the data freshness will recover automatically once the workflow runs again.

---

**Note:** The git push rejection in the plan24 log was transient (rebase succeeded and push completed). The upload‑artifact path error is the actionable failure. No local PC involvement is visible from here.
