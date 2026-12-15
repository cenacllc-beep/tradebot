**Status Report — 2026-12-15 23:44 UTC**

---

### 1. `plan19.yml` — stale (no run for 5.6 h, schedule expects ≤3 h)
**Likely cause:** The scheduled trigger didn’t fire — possible runner queue backlog, a mis‑cron expression, or the workflow file was changed and not re‑registered.  
**Next step:** Check the workflow’s “Timing” tab in Actions to see if the cron schedule is still active; if it looks correct, manually dispatch a run to unblock the pipeline.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The artifact uploaded successfully (ID 16868829010), but seconds later the `verify-upload` step got a 404 “ArtifactGone”. This is a race condition: GitHub sometimes makes the artifact unavailable for a brief window after upload, or the artifact was auto‑cleaned by a retention policy.  
**Next step:** In `tools/plan24_persistence.py verify-upload`, add a short retry/backoff (e.g., 3× with 10 s sleep) before treating a 404 as fatal. Re‑run the workflow after the change.

---

### 3. `research/data/plan19` — stale (last commit 5.6 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem #1 — the plan19 workflow hasn’t run, so no new data commit was pushed.  
**Next step:** Fix problem #1; the data freshness will recover automatically on the next successful plan19 run.

---

**Note:** I cannot see your local PC. If the plan19 schedule relies on a self‑hosted runner that’s offline, that would also explain the stall — check the runner status in Settings → Actions → Runners.
