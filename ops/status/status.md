# Backup AI status

Generated 2026-12-07 08:30 La Paz (2026-12-07T12:30:44Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 83.5 h (schedule allows 30.0 h)
- plan23.yml: no run for 4.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47681821793)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.1 | 3.0 |
| plan10.yml | manual-only | 562.7 | - |
| plan11.yml | manual-only | 118.7 | - |
| plan15.yml | manual-only | 442.8 | - |
| plan16.yml | manual-only | 433.2 | - |
| plan17.yml | manual-only | 433.2 | - |
| plan18.yml | manual-only | 413.5 | - |
| plan19.yml | running | 1.1 | 3.0 |
| plan20.yml | manual-only | 111.4 | - |
| plan21.yml | stale | 83.5 | 30.0 |
| plan22.yml | manual-only | 112.5 | - |
| plan23.yml | stale | 4.5 | 3.0 |
| plan24.yml | failed | 18.6 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 443.9 | - |
| probe19.yml | manual-only | 274.4 | - |
| probe22.yml | manual-only | 118.7 | - |
| tradebot-scan.yml | ok | 2.6 | 26.5 |
| tradebot-settle.yml | ok | 11.9 | 26.0 |
| trial-scan-backstop.yml | ok | 2.7 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-07T12:30:19Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-07T12:05:16Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 115.4 | - |
| research/results | info | 2026-12-03T14:59:39Z | 93.5 | - |
| trial | ok | 2026-12-07T00:58:50Z | 11.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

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
