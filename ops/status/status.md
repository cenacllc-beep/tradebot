# Backup AI status

Generated 2026-12-04 00:45 La Paz (2026-12-04T04:45:40Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 4
- plan19.yml: no run for 5.3 h (schedule allows 3.0 h)
- plan23.yml: scheduled but has never run
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47131726794)
- research/data/plan19 last committed 5.3 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.1 | 3.0 |
| plan10.yml | manual-only | 483.0 | - |
| plan11.yml | manual-only | 38.9 | - |
| plan15.yml | manual-only | 363.0 | - |
| plan16.yml | manual-only | 353.4 | - |
| plan17.yml | manual-only | 353.4 | - |
| plan18.yml | manual-only | 333.8 | - |
| plan19.yml | stale | 10.7 | 3.0 |
| plan20.yml | manual-only | 31.6 | - |
| plan21.yml | ok | 3.8 | 30.0 |
| plan22.yml | manual-only | 32.8 | - |
| plan23.yml | no-runs | - | 3.0 |
| plan24.yml | failed | 13.9 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 364.1 | - |
| probe19.yml | manual-only | 194.6 | - |
| probe22.yml | manual-only | 39.0 | - |
| tradebot-scan.yml | ok | 2.7 | 26.5 |
| tradebot-settle.yml | ok | 8.8 | 26.0 |
| trial-scan-backstop.yml | ok | 2.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-04T04:37:12Z | 0.1 | 6 |
| research/data/plan19 | stale | 2026-12-03T23:25:20Z | 5.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 35.6 | - |
| research/results | info | 2026-12-03T14:59:39Z | 13.8 | - |
| trial | ok | 2026-12-04T01:34:30Z | 3.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (cron mis‑fire, runner queue delay, or workflow disabled).  
**Next step:** Check the workflow’s “Runs” tab for any pending/queued runs; if none, manually trigger a run to verify the schedule works.

---

### 2. `plan23.yml` — scheduled but never run
**Likely cause:** New workflow file not yet picked up by GitHub, or the cron expression is invalid/points to a future time.  
**Next step:** Open the file, confirm the `on.schedule.cron` syntax, then push a trivial change (or use “Run workflow”) to force the first execution.

---

### 3. `plan24.yml` — latest run failed
**Likely cause:** The `actions/upload-artifact` step received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub Actions rejects. The log shows the artifact upload error, then the job continues to commit/push but the run is marked failed because the upload step errored.  
**Next step:** In the workflow, change the artifact `path` to an absolute path inside the workspace (e.g., `${{ github.workspace }}/../plan24_store` or a path under `${{ runner.temp }}`) so it contains no `..`.

---

### 4. `research/data/plan19` — data stale (last commit 5.3 h ago, limit 3 h)
**Likely cause:** The plan19 workflow (which should refresh this data) hasn’t run in 5.3 h (see problem 1), so no new commit was made.  
**Next step:** Fix problem 1; once plan19 runs successfully it will commit fresh data and clear this staleness.

---

**Note:** I cannot see your local machine. If any of the above workflows depend on local scripts or secrets that only exist on your PC, you’ll need to verify those separately.
