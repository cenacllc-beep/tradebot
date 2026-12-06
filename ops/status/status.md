# Backup AI status

Generated 2026-12-06 14:09 La Paz (2026-12-06T18:09:59Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- plan21.yml: no run for 65.2 h (schedule allows 30.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 1.5 | 3.0 |
| plan10.yml | manual-only | 544.4 | - |
| plan11.yml | manual-only | 100.3 | - |
| plan15.yml | manual-only | 424.4 | - |
| plan16.yml | manual-only | 414.9 | - |
| plan17.yml | manual-only | 414.8 | - |
| plan18.yml | manual-only | 395.2 | - |
| plan19.yml | ok | 7.9 | 3.0 |
| plan20.yml | manual-only | 93.0 | - |
| plan21.yml | stale | 65.2 | 30.0 |
| plan22.yml | manual-only | 94.2 | - |
| plan23.yml | ok | 1.1 | 3.0 |
| plan24.yml | failed | 0.3 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 425.6 | - |
| probe19.yml | manual-only | 256.0 | - |
| probe22.yml | manual-only | 100.4 | - |
| tradebot-scan.yml | ok | 4.4 | 26.5 |
| tradebot-settle.yml | ok | 17.6 | 26.0 |
| trial-scan-backstop.yml | ok | 4.9 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-06T18:07:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-06T15:25:20Z | 2.7 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 97.0 | - |
| research/results | info | 2026-12-03T14:59:39Z | 75.2 | - |
| trial | ok | 2026-12-06T00:58:45Z | 17.2 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions**

---

### 1. `plan21.yml` — **stale** (no run for 65.2 h, schedule allows 30 h)

**Likely cause**  
The scheduled trigger (cron) either didn’t fire or the workflow was disabled/paused. Since the schedule permits a run every 30 h, a 65 h gap means at least two expected runs were missed.

**Suggested next step**  
Check the workflow’s “Runs” tab on GitHub: verify the cron expression is correct, the workflow file hasn’t been renamed/moved, and the repository’s Actions permissions allow scheduled runs. If everything looks correct, manually trigger a run (Run workflow → “Run workflow”) to unblock the schedule.

---

### 2. `plan24.yml` — **failed** (latest run error)

**Likely cause**  
Two issues in the same run:
1. **Artifact upload failed** — `actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
2. **Data fetch incomplete** — The download step logged `market_days: 88` still to fetch and “failed this run (tried again later)”.

The git push initially failed (rejected non-fast-forward) but succeeded after rebase; the job still failed because the artifact step errored out.

**Suggested next step**  
Fix the artifact path in the workflow: use an absolute path or a path relative to the workspace root (e.g., `${{ github.workspace }}/../plan24_store` → `${{ runner.temp }}/plan24_store` or copy the store into the workspace before upload). After that, re-run the workflow; the data-fetch retry logic should pick up the remaining 88 market days on the next execution.

---

**Note** — I cannot see your local PC. If the cron for `plan21.yml` relies on a local trigger (e.g., a self-hosted runner that was offline), the stale state may originate there.
