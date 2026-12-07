**GitHub Actions Status Report — 2026-12-07**

| Workflow | State | Problem | Likely Cause | Suggested Next Step |
|----------|-------|---------|--------------|---------------------|
| plan21.yml | stale | No run for 75 h (schedule allows 30 h) | Scheduled trigger didn’t fire (GitHub Actions cron can be delayed or skipped if the repo has no recent activity). | Check the workflow’s `on.schedule` cron expression; manually trigger a run from the Actions UI to verify it still works. |
| plan23.yml | stale | No run for 4.7 h (schedule allows 3 h) | Same as above — scheduled trigger missed its window. | Same as plan21: verify cron and manually trigger once. |
| plan24.yml | failed | Latest run failed with `http.client.IncompleteRead` from IEM METAR fetch | Transient network/partial response from the external Iowa Environmental Mesonet service (not a code bug). | Re-run the workflow (it will retry the download). If it fails again, add a retry/backoff around the IEM call in `research/plan11.py` (but do not change frozen research code without review). |

**Notes**
- The plan24 failure is an external-service hiccup; the artifact upload step also warned about a relative path (`../plan24_store`), but that didn’t cause the failure.
- No other workflows or data feeds show problems.
- I cannot see your local PC; if the stale workflows are also meant to run locally, check your local scheduler separately.
