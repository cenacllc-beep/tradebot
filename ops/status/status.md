# Backup AI status

Generated 2026-12-12 08:58 La Paz (2026-12-12T12:58:22Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 3.5 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48919565722)
- research/data/plan19 last committed 3.6 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 3.5 | 3.0 |
| plan10.yml | manual-only | 683.2 | - |
| plan11.yml | manual-only | 239.1 | - |
| plan15.yml | manual-only | 563.2 | - |
| plan16.yml | manual-only | 553.7 | - |
| plan17.yml | manual-only | 553.6 | - |
| plan18.yml | manual-only | 534.0 | - |
| plan19.yml | stale | 8.8 | 3.0 |
| plan20.yml | manual-only | 231.8 | - |
| plan21.yml | ok | 14.8 | 30.0 |
| plan22.yml | manual-only | 233.0 | - |
| plan23.yml | running | 1.9 | 3.0 |
| plan24.yml | failed | 10.5 | 30.0 |
| plan26.yml | manual-only | 66.4 | - |
| plan27.yml | running | 0.5 | - |
| plan28.yml | ok | 1.0 | 28.4 |
| plan29.yml | manual-only | 66.3 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 564.4 | - |
| probe19.yml | manual-only | 394.9 | - |
| probe22.yml | manual-only | 239.2 | - |
| probe27.yml | manual-only | 71.3 | - |
| tradebot-scan.yml | ok | 15.9 | 26.5 |
| tradebot-settle.yml | ok | 3.0 | 26.0 |
| trial-scan-backstop.yml | ok | 3.0 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-12T12:57:11Z | 0.0 | 6 |
| research/data/plan19 | stale | 2026-12-12T09:25:19Z | 3.6 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 235.9 | - |
| research/results | info | 2026-12-12T12:12:58Z | 0.8 | - |
| trial | ok | 2026-12-12T09:54:50Z | 3.1 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 3.5 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire — either the workflow file’s cron expression is wrong, the workflow was disabled/renamed, or GitHub’s scheduler skipped it.  
**Next step:** Open the workflow file and verify the `on.schedule.cron` line; then manually trigger a run from the Actions UI to confirm it works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the same run:
- **Artifact upload failed:** `actions/upload-artifact` received a path containing `..` (`/home/runner/work/tradebot/tradebot/../plan24_store`), which GitHub now rejects.
- **Git push conflict:** A concurrent push caused a rejection; the retry-with-rebase succeeded, but the job had already failed from the upload step.  
**Next step:** Fix the artifact path to be a simple relative path (e.g., `plan24_store` or `../plan24_store` from the repo root) so it contains no `..`. Re-run the workflow.

---

### 3. `research/data/plan19` — stale (last commit 3.6 h ago, limit 3 h)
**Likely cause:** This data directory is updated by `plan19.yml`. Since that workflow hasn’t run (problem 1), no new commits landed.  
**Next step:** Resolving problem 1 will automatically refresh this data. Verify after the next successful `plan19.yml` run.

---

**Note:** All other jobs and data feeds are healthy. No local PC issues are visible from here.
