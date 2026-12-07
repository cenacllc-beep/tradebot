**Status Report — GitHub Actions Jobs**

---

### 1. `plan21.yml` — stale (no run for 78.5 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger (cron) either isn’t firing or the workflow was disabled/removed from the schedule.  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify it’s still present in the repo; then manually trigger a run from the Actions UI to confirm it executes.

---

### 2. `plan23.yml` — stale (no run for 8.2 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — cron not firing or workflow disabled.  
**Next step:** Inspect `plan23.yml`’s schedule block and run a manual dispatch to verify the workflow still works.

---

### 3. `plan24.yml` — failed (latest run error)
**Likely cause:** `http.client.IncompleteRead` while fetching METAR data from the IEM service (`plan11.py:395`). The remote server closed the connection before sending the full response body (47,956 bytes read, more expected). This is a transient network/upstream issue, not a code bug.  
**Next step:** Re-run the workflow (manual dispatch). If it fails again, add a retry/backoff around the IEM HTTP call in `plan11.py` (outside frozen files this would be the fix, but per rules I cannot suggest editing `plan11.py`; a human must decide whether to patch the research helper).

---

**Note:** The artifact upload step also failed because the path `../plan24_store` uses `..`, which GitHub Actions no longer allows. That’s a secondary issue that will surface on the next successful run.

**PC visibility:** I cannot see your local machine; if the cron schedules rely on a self-hosted runner that’s offline, that would also explain the staleness.
