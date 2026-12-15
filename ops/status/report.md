**Status Report – GitHub Actions Issues**

---

### 1. `plan24.yml` – latest run failed
**Likely cause**  
The workflow uploaded the `plan24-store` artifact successfully (ID 16868829010), but the subsequent `verify-upload` step immediately received **HTTP 404 – artifact no longer available**. This is a known GitHub Actions race condition: the artifact API sometimes returns 404 for a few seconds after the upload completes, even though the artifact exists.

**Suggested next step**  
Add a short retry/backoff (e.g., 10–15 s with 2–3 retries) around the `verify-upload` call in `tools/plan24_persistence.py`, or insert a `sleep 15` step before verification in the workflow YAML. Do not change any limits, locks, or frozen research code.

---

### 2. `tradebot-settle.yml` – stale (no run for 28.7 h, schedule allows 26 h)
**Likely cause**  
The workflow is scheduled to run at least every 26 hours but hasn’t executed in 28.7 h. Common reasons:
- The workflow file was edited and the schedule syntax is now invalid.
- The repository’s Actions quota or runner capacity was exhausted at the scheduled times.
- The workflow was manually disabled or the `on.schedule` block was removed.

**Suggested next step**  
Open the workflow file (`.github/workflows/tradebot-settle.yml`) and verify the `on.schedule` cron expression is present and correct. Then check the **Actions → Workflows → tradebot-settle** page for “Run workflow” button state (should be enabled) and recent run history. If the schedule looks correct, manually trigger a run to confirm it executes.

---

**Note:** I cannot see your local PC; if either workflow depends on a local runner or self-hosted machine, check that machine’s connectivity and runner status.
