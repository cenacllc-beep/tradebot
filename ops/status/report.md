**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 8.7 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. Manually trigger a run to verify it works.

---

### 2. `plan23.yml` — scheduled but never run
**Likely cause:** New workflow file hasn’t had its first scheduled trigger yet, or the cron schedule is in the future / mis‑written.  
**Next step:** Open `plan23.yml`, verify the `on.schedule` cron, then run it manually once to confirm it executes.

---

### 3. `plan24.yml` — latest run failed
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions rejects `..` in artifact paths.  
The subsequent git commit/push actually succeeded (commit created, rebase + push completed), but the workflow fails because the artifact upload step errored.  
**Next step:** Fix the artifact path in the workflow (use an absolute path or a path relative to the workspace root, e.g. `plan24_store` or `${{ github.workspace }}/../plan24_store` without `..` traversal). Re‑run the workflow.

---

### 4. `research/data/plan19` — data stale (last commit 8.7 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commit was pushed.  
**Next step:** Resolve problem #1; the data freshness will recover automatically on the next successful run.

---

**Note:** `plan23.yml` has never run, so its data freshness isn’t tracked yet. No PC‑side issues are visible from the CI logs.
