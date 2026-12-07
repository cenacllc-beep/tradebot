**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 6.5 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire, or the workflow was disabled/paused.  
**Next step:** Check the workflow’s “Runs” tab on GitHub — see if it’s queued, disabled, or hitting a concurrency limit. If it’s a cron schedule, verify the cron expression and timezone in the YAML.

---

### 2. `plan21.yml` — stale (no run for 94.2 h, schedule allows 30 h)
**Likely cause:** Same class of issue as plan19 — scheduled trigger not firing. The longer gap suggests it may have been missed for multiple cycles.  
**Next step:** Same as above — open the workflow on GitHub, confirm it’s enabled, and check recent workflow-run history for any pattern (e.g., only runs on weekdays).

---

### 3. `plan24.yml` — failed (run 47681821793)
**Likely cause:** Network-level `http.client.IncompleteRead` while fetching METAR data from the IEM service (`plan11.py:http_iem`). The remote server closed the connection before sending the full response. This is a transient upstream/network issue, not a code bug.  
**Next step:** Re-run the workflow manually from the Actions UI. If it fails again, add a retry/backoff around the `get_bytes` call in `plan11.py` (but that file is research code — you’d need a human to approve any change).

---

### 4. `research/data/plan19` — stale (last commit 6.8 h ago, limit 3 h)
**Likely cause:** The job that writes to this data path (likely plan19.yml) hasn’t run, so no new commit was pushed.  
**Next step:** Fix the plan19.yml stale run (item 1). Once that workflow runs and commits, this data freshness will recover automatically.

---

**Note:** The artifact-upload error in the plan24 log (`Relative pathing '.' and '..' is not allowed`) is a side effect of the earlier failure — it won’t block the next successful run. No action needed there.

**PC-side issues:** None of these problems indicate an issue on your local machine; all are GitHub Actions scheduling or upstream network behavior.
