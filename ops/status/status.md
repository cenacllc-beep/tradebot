# Backup AI status

Generated 2026-12-08 19:44 La Paz (2026-12-08T23:44:09Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 5.3 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47938672380)
- research/data/plan19 last committed 5.3 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 0.3 | 3.0 |
| plan10.yml | manual-only | 598.0 | - |
| plan11.yml | manual-only | 153.9 | - |
| plan15.yml | manual-only | 478.0 | - |
| plan16.yml | manual-only | 468.4 | - |
| plan17.yml | manual-only | 468.4 | - |
| plan18.yml | manual-only | 448.7 | - |
| plan19.yml | stale | 10.6 | 3.0 |
| plan20.yml | manual-only | 146.6 | - |
| plan21.yml | ok | 6.8 | 30.0 |
| plan22.yml | manual-only | 147.8 | - |
| plan23.yml | running | 3.4 | 3.0 |
| plan24.yml | failed | 2.3 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 479.1 | - |
| probe19.yml | manual-only | 309.6 | - |
| probe22.yml | manual-only | 153.9 | - |
| tradebot-scan.yml | ok | 8.0 | 26.5 |
| tradebot-settle.yml | ok | 17.5 | 26.0 |
| trial-scan-backstop.yml | ok | 8.3 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-08T23:22:08Z | 0.4 | 6 |
| research/data/plan19 | stale | 2026-12-08T18:25:20Z | 5.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 150.6 | - |
| research/results | info | 2026-12-03T14:59:39Z | 128.7 | - |
| trial | ok | 2026-12-08T06:15:58Z | 17.5 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan19.yml` — stale (no run for 5.3 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger (cron) didn’t fire, or the workflow was disabled/unscheduled. Since the data commit (`research/data/plan19`) is also 5.3 h old, the workflow simply hasn’t executed.  
**Next step:** Check the workflow file’s `on.schedule` cron expression and verify the workflow is enabled in the Actions tab. If the cron looks correct, manually trigger a run to confirm it works.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** Two issues in the log:
- **Artifact upload failed:** `actions/upload-artifact` rejected the path `/home/runner/work/tradebot/tradebot/../plan24_store` because `..` is not allowed.
- **Git push initially rejected** (remote had new commits), but the rebase/push retry succeeded. The job still failed because the upload step errored first.  
**Next step:** Fix the artifact path — use an absolute path or a path relative to the workspace root (e.g., `plan24_store` or `${{ github.workspace }}/../plan24_store` won’t work; write the store inside the workspace or use `actions/upload-artifact@v4` with a valid relative path). Re-run the workflow after the fix.

---

### 3. `research/data/plan19` — stale (last commit 5.3 h ago, limit 3 h)
**Likely cause:** Direct consequence of `plan19.yml` not running. The data commit is produced by that workflow.  
**Next step:** Resolving problem #1 will automatically refresh this data. No separate action needed.

---

**Note:** I cannot see your local PC. If `plan19.yml`’s cron is correct and the workflow is enabled but still doesn’t run, the issue could be GitHub’s scheduler (rare) or a repository-level Actions permission setting — check the Actions “General” settings page.
