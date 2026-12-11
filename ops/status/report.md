**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 4.9 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger isn’t firing. Common reasons: workflow file has a syntax error in the `on.schedule` cron, the workflow is disabled in the Actions UI, or the repository’s Actions permissions block scheduled runs.  
**Next step:** Open the workflow in the Actions tab, confirm it’s enabled, and verify the cron expression (e.g., `0 */3 * * *`). If it looks correct, trigger a manual run to see if it executes.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step fails because the path uses `..`:
```
/home/runner/work/tradebot/tradebot/../plan24_store
```
GitHub Actions forbids `..` in artifact paths. The git push initially rejected (concurrent update) but succeeded on retry after rebase — that part recovered.  
**Next step:** Change the `path` input to an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` won’t work; use a directory inside the workspace or set `working-directory` appropriately).

---

### 3. `research/data/plan19` — stale (last commit 5.2 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — the `plan19` workflow hasn’t run, so no new data commits are produced.  
**Next step:** Fix Problem 1; once `plan19.yml` runs on schedule, it should commit fresh data and clear this staleness.

---

**Note:** I cannot see your local PC. If the `plan19` schedule works in GitHub but you’re testing locally, ensure you’re not relying on a local scheduler that may be down.
