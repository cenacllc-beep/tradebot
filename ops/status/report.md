**Status Report — GitHub Actions & Data Feeds**

1. **plan23.yml — scheduled but never run**  
   *Likely cause*: The cron schedule hasn’t fired yet, or the workflow file has a syntax error that prevents scheduling.  
   *Next step*: Open the workflow file, verify the `on.schedule.cron` expression, then use “Run workflow” manually to confirm it executes.

2. **tradebot-settle.yml — no run for 27.2 h (schedule allows 26 h)**  
   *Likely cause*: The last scheduled run failed or was skipped (quota exhaustion, missing permissions, or a silent error).  
   *Next step*: Check the workflow’s run history for the last attempt; look for red runs or “skipped” entries. Re-run the latest failed run manually to see the error.

3. **research/data/live20 — last commit 21 h ago (limit 6 h)**  
   *Likely cause*: The local process that pushes fresh data to this path (likely running on your PC) hasn’t executed in over 21 hours.  
   *Next step*: On your PC, verify the data-collection script/cron is still running and has network access to push commits. If it’s a GitHub Actions job, check that workflow for failures.
