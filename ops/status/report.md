**Status Report — GitHub Actions (2026-12-07)**

---

### 1. `plan21.yml` — **Stale** (no run for 71.6 h, schedule expects ≤30 h)
**Likely cause:** The scheduled trigger (cron) isn’t firing — possibly the workflow file was edited and the schedule removed, the repo’s Actions are paused, or the cron syntax is invalid.  
**Next step:** Open the workflow file in the GitHub UI, verify the `on.schedule.cron` line exists and is valid, and check *Actions → General → Workflow permissions* to ensure Actions aren’t disabled for this repo.

---

### 2. `plan24.yml` — **Failed** (IncompleteRead from IEM METAR endpoint)
**Likely cause:** The Iowa Environmental Mesonet (mesonet.agron.iastate.edu) returned a truncated HTTP response while the runner was downloading METAR data (`plan11.py:348` → `r.read()`). This is a transient network/server issue on the remote side, not a code bug.  
**Next step:** Re-run the workflow manually (Actions → plan24.yml → “Run workflow”). If it fails again, add a retry/backoff around the `http_iem` call in `plan11.py` (outside frozen files this would be the fix, but per rules I cannot suggest editing `plan11.py`; a manual re-run is the only allowed action here).

---

**Note:** I cannot see your local PC — if the stale `plan21.yml` is due to a local-only change (e.g., you disabled the cron locally but didn’t push), you’ll need to push the corrected workflow file.
