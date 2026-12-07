**GitHub Actions Status Report — 2026-12-07 08:52 UTC**

---

### 1. `live20.yml` — **stale** (no run for 7.0 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis-match, workflow disabled, or runner queue delay).  
**Next step:** Check the workflow file’s `on.schedule` cron expression and confirm the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to verify the runner picks it up.

---

### 2. `plan21.yml` — **stale** (no run for 79.9 h, schedule allows 30.0 h)
**Likely cause:** Same class of issue as `live20.yml` — scheduled trigger not firing for an extended period.  
**Next step:** Inspect `plan21.yml`’s cron schedule and workflow enabled state. Manually run once to confirm the pipeline works; then monitor the next scheduled window.

---

### 3. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)
**Likely cause:** Network-level HTTP truncation while fetching METAR data from the IEM service (`http.client.IncompleteRead: 47956 bytes read`). The request started but the response stream closed early. This is a transient upstream / network issue, not a code bug.  
**Next step:** Re-run the workflow (it will retry the download). If it fails again, add a retry/backoff wrapper around the IEM fetch in `research/plan11.py` (outside frozen files) or increase the HTTP timeout. The artifact-upload path error (`..` not allowed) is a secondary symptom of the early failure — it will resolve once the main job succeeds.

---

**Note:** I cannot see your local PC; if the stale workflows are also triggered from a local machine (e.g., `act` or a self-hosted runner), check that machine’s connectivity and scheduler.
