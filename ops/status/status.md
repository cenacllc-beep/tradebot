# Backup AI status

Generated 2026-12-05 11:23 La Paz (2026-12-05T15:23:24Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 38.4 h (schedule allows 30.0 h)
- plan23.yml: no run for 6.4 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 4.8 | 3.0 |
| plan10.yml | manual-only | 517.6 | - |
| plan11.yml | manual-only | 73.5 | - |
| plan15.yml | manual-only | 397.7 | - |
| plan16.yml | manual-only | 388.1 | - |
| plan17.yml | manual-only | 388.1 | - |
| plan18.yml | manual-only | 368.4 | - |
| plan19.yml | running | 4.8 | 3.0 |
| plan20.yml | manual-only | 66.3 | - |
| plan21.yml | stale | 38.4 | 30.0 |
| plan22.yml | manual-only | 67.4 | - |
| plan23.yml | stale | 6.4 | 3.0 |
| plan24.yml | failed | 21.4 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 398.8 | - |
| probe19.yml | manual-only | 229.3 | - |
| probe22.yml | manual-only | 73.6 | - |
| tradebot-scan.yml | ok | 1.9 | 26.5 |
| tradebot-settle.yml | ok | 14.0 | 26.0 |
| trial-scan-backstop.yml | ok | 2.2 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T14:53:19Z | 0.5 | 6 |
| research/data/plan19 | ok | 2026-12-05T15:05:27Z | 0.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 70.3 | - |
| research/results | info | 2026-12-03T14:59:39Z | 48.4 | - |
| trial | ok | 2026-12-05T01:23:51Z | 14.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Jobs**

---

### 1. `plan21.yml` — **stale** (no run for 38.4 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler can be delayed, the workflow file’s `on.schedule` cron may be mis-specified, or the workflow was disabled/edited without a new commit to re-register it.  
**Next step:** Open the workflow file, verify the cron expression, and push a no-op commit (e.g., update a comment) to force re-registration. Then watch the next scheduled window.

---

### 2. `plan23.yml` — **stale** (no run for 6.4 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler delay, cron typo, or workflow not re-registered after a change.  
**Next step:** Check the cron in `plan23.yml`, push a trivial commit to re-register, and confirm the next run appears in the Actions tab.

---

### 3. `plan24.yml` — **failed** (latest run: https://github.com/cenacllc-beep/tradebot/actions/runs/47392879220)
**Likely cause:** The **artifact upload step** failed with:  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The job then proceeded to commit and push (which succeeded after a rebase), but the failed upload step marks the whole run as failed.  
**Next step:** In `plan24.yml`, change the `actions/upload-artifact` `path` to an absolute path or a path relative to the workspace root (e.g., `plan24_store` after copying the store there, or `${{ github.workspace }}/../plan24_store` is still invalid — use a step to copy the store into `$GITHUB_WORKSPACE/plan24_store` first). Re-run the workflow.

---

**Note:** I cannot see your local PC. If the scheduled workflows (plan21, plan23) still don’t run after re-registration, check whether the repository’s Actions settings allow scheduled workflows and whether the default branch is correct.
