**GitHub Actions Status Report**

**plan23.yml — stale (no run for 9.3 h, schedule expects ≤3 h)**
- **Likely cause:** The scheduled trigger didn’t fire (cron mis‑configured, workflow disabled, or runner queue backlog).
- **Next step:** Check the workflow file’s `on.schedule` cron expression and ensure the workflow is enabled in the Actions tab. If it looks correct, manually trigger a run to verify the runner picks it up.

**plan28.yml — failed (latest run error)**
- **Likely cause:** The ECMWF data fetch returned **401 Unauthorized** for 2026‑12‑15 and **404 Not Found** for 2026‑12‑16 (the latter may simply not be published yet). The 401 suggests missing or expired API credentials for the ECMWF endpoint.
- **Next step:** Verify that the GitHub Actions [REDACTED] the ECMWF API key/token is present and valid. If the key rotated, update the secret. For the 404, confirm whether the 12z run for 2026‑12‑16 should already be available; if not, adjust the script to skip future dates gracefully.

*Note: I cannot see your local PC; if the ECMWF credentials are stored locally rather than in GitHub secrets, that would also explain the 401.*
