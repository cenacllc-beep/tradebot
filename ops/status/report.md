**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 7 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or GitHub Actions scheduler delay).  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then manually trigger a run from the Actions tab to confirm it executes.

---

### 2. `plan24.yml` — failed (latest run error)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — GitHub Actions forbids `..` in artifact paths.  
The subsequent git commit/push retry logic succeeded, but the job fails because the upload step errored.  
**Next step:** Change the `path` input in the upload-artifact step to an absolute path inside the workspace (e.g. `${{ github.workspace }}/../plan24_store` won’t work; copy the store into `$GITHUB_WORKSPACE/plan24_store` first, then upload that).

---

### 3. `research/data/plan19` — stale (last commit 7 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — the plan19 workflow that updates this data hasn’t run.  
**Next step:** Fix Problem 1; the data commit will resume automatically once the workflow runs again.

---

**Note:** I cannot see your local PC. If the plan19 schedule works on GitHub but the runner never picks it up, check repository Actions permissions and runner availability.
