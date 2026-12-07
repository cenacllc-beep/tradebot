**Status Report — GitHub Actions Jobs**

---

### 1. `plan21.yml` — **stale** (no run for 83.5 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: workflow file has a syntax error in the `on.schedule` cron, the workflow was disabled in the UI, or GitHub’s scheduler skipped it (rare but happens).  
**Next step:** Open the workflow file and verify the `on.schedule` cron expression is valid. Then go to the Actions tab → “plan21” → “Run workflow” manually once. If that works, the next scheduled run should resume.

---

### 2. `plan23.yml` — **stale** (no run for 4.5 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler didn’t trigger. Since the gap is smaller, it may just be a transient delay, but 1.5 h past the window suggests the same root cause.  
**Next step:** Check the cron expression in `plan23.yml`. Trigger a manual run from the Actions UI. If it succeeds, monitor the next scheduled run.

---

### 3. `plan24.yml` — **failed** (latest run error: `http.client.IncompleteRead`)
**Likely cause:** The job downloads METAR data from the Iowa Environmental Mesonet (IEM). The HTTP response was cut off mid-stream (`IncompleteRead: 47956 bytes read`). This is a transient network/server issue on the IEM side, not a code bug.  
**Next step:** Re-run the workflow manually (Actions → plan24 → “Run workflow”). The fetch usually succeeds on retry. If it fails repeatedly, the IEM endpoint may be throttling or down — wait a few hours and try again.

---

**Note:** I cannot see your local PC. If manual re-runs also fail, the problem could be runner-side network egress restrictions, but the error trace points to the remote IEM server.
