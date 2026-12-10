# Backup AI status

Generated 2026-12-10 06:43 La Paz (2026-12-10T10:43:15Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 2
- live20.yml: no run for 6.6 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/48436742979)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | stale | 6.6 | 3.0 |
| plan10.yml | manual-only | 633.0 | - |
| plan11.yml | manual-only | 188.8 | - |
| plan15.yml | manual-only | 513.0 | - |
| plan16.yml | manual-only | 503.4 | - |
| plan17.yml | manual-only | 503.4 | - |
| plan18.yml | manual-only | 483.7 | - |
| plan19.yml | ok | 6.7 | 3.0 |
| plan20.yml | manual-only | 181.6 | - |
| plan21.yml | ok | 15.6 | 30.0 |
| plan22.yml | manual-only | 182.7 | - |
| plan23.yml | running | 1.2 | 3.0 |
| plan24.yml | failed | 10.6 | 30.0 |
| plan26.yml | manual-only | 16.1 | - |
| plan27.yml | running | 0.5 | - |
| plan28.yml | ok | 20.1 | 28.4 |
| plan29.yml | manual-only | 16.1 | - |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 514.1 | - |
| probe19.yml | manual-only | 344.6 | - |
| probe22.yml | manual-only | 188.9 | - |
| probe27.yml | manual-only | 21.0 | - |
| tradebot-scan.yml | ok | 16.6 | 26.5 |
| tradebot-settle.yml | ok | 2.8 | 26.0 |
| trial-scan-backstop.yml | ok | 2.8 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-10T10:42:08Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-10T09:25:22Z | 1.3 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 185.6 | - |
| research/results | info | 2026-12-10T09:43:06Z | 1.0 | - |
| trial | ok | 2026-12-10T07:54:13Z | 2.8 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `live20.yml` — stale (no run for 6.6 h, schedule allows 3.0 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub Actions scheduler delay, workflow file syntax error, or the runner queue was backed up.  
**Next step:** Open the workflow run history for `live20.yml` and check whether any run is *queued* or *waiting*. If none, manually trigger a run (Actions → live20.yml → “Run workflow”) to verify the workflow still works. If it runs, the scheduler will usually recover on its own.

---

### 2. `plan24.yml` — failed (latest run)
**Likely cause:** The `actions/upload-artifact` step failed with  
`Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.`  
The path uses `..`, which GitHub Actions rejects. The subsequent git commit/push sequence recovered (rebase + push succeeded), but the job status stays failed because the artifact upload step errored.  
**Next step:** Edit the workflow file (`.github/workflows/plan24.yml`) and change the `path:` input for `actions/upload-artifact` to an absolute path without `..` — e.g. `${{ github.workspace }}/../plan24_store` or, better, write the store inside `$GITHUB_WORKSPACE` (e.g. `plan24_store`) and reference `path: plan24_store`. Re-run the workflow to confirm the upload succeeds.

---

**Note:** I cannot see your local PC. If `live20.yml`’s schedule relies on a self-hosted runner that’s offline, that would also explain the stall.
