**Status Report — 2026-12-16 03:25 UTC**

---

### 1. `plan19.yml` — stale (no run for 9.3 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions cron can be delayed or skipped under heavy load), or the workflow file has a syntax/permission issue that prevents it from queuing.  
**Next step:** Open the Actions tab, check “Workflow runs” for `plan19.yml` — if there’s no recent “Queued” entry, manually trigger a run (Run workflow → default branch) to confirm it still works. If it runs, the scheduler will resume on its own.

---

### 2. `plan24.yml` — failed (run 49481295628)
**Likely cause:** The artifact uploaded at 10:44:53 (ID 16868829010) returned **HTTP 404** seconds later when `verify-upload` tried to read it. GitHub sometimes makes a new artifact briefly invisible while it finalises replication across storage nodes.  
**Next step:** Re-run the failed workflow from the Actions UI (Re-run all jobs). The race usually clears on a fresh attempt. If it recurs, add a short `sleep 10` before the `verify-upload` step in the workflow YAML (this is a workflow-file change, not frozen code).

---

### 3. `research/data/plan19` — stale (last commit 9.3 h ago, limit 3 h)
**Likely cause:** Direct consequence of Problem 1 — the plan19 workflow hasn’t run, so no new data commit was pushed.  
**Next step:** Fix Problem 1; the data freshness will recover automatically on the next successful plan19 run.

---

**Note:** I cannot see your local PC. If the manual re-run of `plan24.yml` still fails with the same 404, the issue may be a GitHub-side artifact replication delay — in that case, wait a few minutes and retry, or contact GitHub Support if it persists.
