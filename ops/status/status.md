# Backup AI status

Generated 2026-12-10 14:51 La Paz (2026-12-10T18:51:38Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan19.yml: no run for 9.4 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)
- research/data/plan19 last committed 9.4 h ago (limit 3 h)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 5.1 | 3.0 |
| plan10.yml | manual-only | 641.1 | - |
| plan11.yml | manual-only | 197.0 | - |
| plan15.yml | manual-only | 521.1 | - |
| plan16.yml | manual-only | 511.6 | - |
| plan17.yml | manual-only | 511.5 | - |
| plan18.yml | manual-only | 491.9 | - |
| plan19.yml | stale | 14.8 | 3.0 |
| plan20.yml | manual-only | 189.7 | - |
| plan21.yml | ok | 23.7 | 30.0 |
| plan22.yml | manual-only | 190.9 | - |
| plan23.yml | running | 0.7 | 3.0 |
| plan24.yml | failed | 18.7 | 30.0 |
| plan26.yml | manual-only | 24.2 | - |
| plan27.yml | running | 3.6 | - |
| plan28.yml | ok | 4.3 | 28.4 |
| plan29.yml | manual-only | 24.2 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 522.2 | - |
| probe19.yml | manual-only | 352.7 | - |
| probe22.yml | manual-only | 197.1 | - |
| probe27.yml | manual-only | 29.2 | - |
| tradebot-scan.yml | ok | 3.4 | 26.5 |
| tradebot-settle.yml | ok | 10.9 | 26.0 |
| trial-scan-backstop.yml | ok | 3.5 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T18:40:08Z | 0.2 | 6 |
| research/data/plan19 | stale | 2026-12-10T09:25:22Z | 9.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 193.7 | - |
| research/results | info | 2026-12-10T14:04:51Z | 4.8 | - |
| trial | ok | 2026-12-10T07:54:13Z | 11.0 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — 2026-12-10**

### 1. `plan19.yml` — stale (no run for 9.4 h, schedule allows 3 h)
**Likely cause:** The scheduled trigger didn’t fire (GitHub Actions scheduler delay, mis‑cron, or workflow disabled).  
**Next step:** Open the workflow file and verify the `on.schedule.cron` expression; then manually trigger a run from the Actions UI to confirm it executes.

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step received an invalid path:  
`/home/runner/work/tradebot/tradebot/../plan24_store` — the action rejects `..` relative paths.  
**Next step:** Edit the workflow to use an absolute path (e.g., `${{ github.workspace }}/../plan24_store` or a path fully inside the workspace) for the `path` input of `actions/upload-artifact`.

### 3. `research/data/plan19` — stale (last commit 9.4 h ago, limit 3 h)
**Likely cause:** Direct consequence of problem 1 — the plan19 workflow hasn’t run, so no new data commits.  
**Next step:** Fix problem 1; the data freshness will recover automatically once the workflow runs again.

---

**Note:** The git push rejection in the plan24 log was transient (rebase succeeded and push completed). The upload‑artifact path error is the actionable failure. No local PC involvement is visible from here.
