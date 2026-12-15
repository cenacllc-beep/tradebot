# Backup AI status

Generated 2026-12-15 19:27 La Paz (2026-12-15T23:27:10Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 5.3 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/49481295628)
- research/data/plan19 last committed 5.4 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.0 | 3.0 |
| plan10.yml | manual-only | 765.7 | - |
| plan11.yml | manual-only | 321.6 | - |
| plan15.yml | manual-only | 645.7 | - |
| plan16.yml | manual-only | 636.1 | - |
| plan17.yml | manual-only | 636.1 | - |
| plan18.yml | manual-only | 616.5 | - |
| plan19.yml | stale | 10.8 | 3.0 |
| plan20.yml | manual-only | 314.3 | - |
| plan21.yml | ok | 24.4 | 30.0 |
| plan22.yml | manual-only | 315.5 | - |
| plan23.yml | running | 5.0 | 3.0 |
| plan24.yml | failed | 16.8 | 30.0 |
| plan26.yml | manual-only | 148.8 | - |
| plan27.yml | manual-only | 32.8 | - |
| plan28.yml | ok | 3.8 | 28.4 |
| plan29.yml | manual-only | 148.8 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 646.9 | - |
| probe19.yml | manual-only | 477.3 | - |
| probe22.yml | manual-only | 321.7 | - |
| probe27.yml | manual-only | 153.8 | - |
| tradebot-scan.yml | ok | 3.0 | 26.5 |
| tradebot-settle.yml | ok | 9.0 | 26.0 |
| trial-scan-backstop.yml | ok | 3.1 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-15T23:26:09Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-15T18:05:19Z | 5.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 318.3 | - |
| research/results | info | 2026-12-15T16:28:15Z | 7.0 | - |
| trial | ok | 2026-12-15T14:25:17Z | 9.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — 2026-12-15 23:27 UTC**

---

### 1. `plan19.yml` — stale (no run for 5.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire — either the workflow file was edited and the schedule removed/changed, or GitHub Actions delayed the run.  
**Next step:** Open the workflow file in the repo and confirm the `on.schedule.cron` line is present and correct; then manually trigger a run from the Actions tab to unblock the pipeline.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The artifact uploaded successfully (`plan24-store.zip`, 3.7 MB), but the subsequent `verify-upload` step couldn’t locate it — GitHub returned **HTTP 404 “ArtifactGone”** when the script tried to read the artifact back. This is a known intermittent GitHub Actions artifact latency issue.  
**Next step:** Re-run the failed workflow from the Actions UI; the artifact will be recreated and the verify step usually succeeds on retry.

---

### 3. `research/data/plan19` — stale (last commit 5.4 h ago, limit 3 h)
**Likely cause:** This data directory is updated by the `plan19.yml` workflow. Since that workflow hasn’t run (see #1), no new commit was pushed.  
**Next step:** Fix #1 first; once `plan19.yml` runs successfully it will commit fresh data and this staleness will clear automatically.

---

**Note:** I cannot see your local machine — if the cron schedule was edited locally but not pushed, that would also explain #1 and #3.
