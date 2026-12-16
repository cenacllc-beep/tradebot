**Status Report — GitHub Actions (plan28.yml)**  

**Problem**  
The `collect` job in `plan28.yml` failed with exit code 1. The log shows the Python script `research/plan28.py collect` attempted to download ECMWF forecast data for three dates:  
- **2026-12-16 (today)**: 404 Not Found — data not yet published.  
- **2026-12-15 (yesterday)**: 401 Unauthorized — authentication failed.  
- **2026-12-14, 2026-12-13**: already stored locally.  

Because the script aborted on the 401, no JSON output files were produced, so the artifact upload step found nothing to upload.

**Likely Cause**  
The ECMWF API returned **401 Unauthorized** for the most recent completed day (2026-12-15). This usually means the API key/[REDACTED] in GitHub Secrets has expired, been revoked, or lacks permission for the requested dataset. Today’s data (2026-12-16) is genuinely not ready yet (404), but the script treats any error as fatal.

**Suggested Next Step**  
Check the ECMWF credentials in the repository’s **GitHub Actions secrets** (Settings → Secrets and variables → Actions). Verify the API key is current and has access to the `ifs/0p25/enfo` dataset. If the key is valid, the issue may be on ECMWF’s side (temporary outage or policy change) — in that case, re-run the workflow later.  

*Note: The failing script lives under `research/`, which is frozen per project rules. Any code change to handle missing/partial data would require a policy exception.*
