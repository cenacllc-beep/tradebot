# Backup AI status

Generated 2026-12-05 17:49 La Paz (2026-12-05T21:49:48Z UTC). Reads GitHub only; the PC is not reachable from here.

Problems: 3
- plan21.yml: no run for 44.9 h (schedule allows 30.0 h)
- plan23.yml: no run for 3.9 h (schedule allows 3.0 h)
- plan24.yml: latest finished run failure (https://github.com/cenacllc-beep/tradebot/actions/runs/47551081509)

| Workflow | State | Age (h) | Limit (h) |
|---|---|---|---|
| backup-ai.yml | running | 0.0 | 6.0 |
| live20.yml | running | 2.6 | 3.0 |
| plan10.yml | manual-only | 524.1 | - |
| plan11.yml | manual-only | 80.0 | - |
| plan15.yml | manual-only | 404.1 | - |
| plan16.yml | manual-only | 394.5 | - |
| plan17.yml | manual-only | 394.5 | - |
| plan18.yml | manual-only | 374.8 | - |
| plan19.yml | running | 2.6 | 3.0 |
| plan20.yml | manual-only | 72.7 | - |
| plan21.yml | stale | 44.9 | 30.0 |
| plan22.yml | manual-only | 73.8 | - |
| plan23.yml | stale | 3.9 | 3.0 |
| plan24.yml | failed | 3.8 | 30.0 |
| plan5-lip.yml | disabled | - | - |
| probe18.yml | manual-only | 405.2 | - |
| probe19.yml | manual-only | 235.7 | - |
| probe22.yml | manual-only | 80.0 | - |
| tradebot-scan.yml | ok | 8.3 | 26.5 |
| tradebot-settle.yml | ok | 20.5 | 26.0 |
| trial-scan-backstop.yml | ok | 8.6 | 27.0 |

| Data | State | Newest commit | Age (h) | Limit (h) |
|---|---|---|---|---|
| research/data/live20 | ok | 2026-12-05T21:49:24Z | 0.0 | 6 |
| research/data/plan19 | ok | 2026-12-05T21:25:21Z | 0.4 | 3 |
| research/data/plan20 | info | 2026-12-02T17:07:15Z | 76.7 | - |
| research/results | info | 2026-12-03T14:59:39Z | 54.8 | - |
| trial | ok | 2026-12-05T01:23:51Z | 20.4 | 30 |

## Report (model: nvidia/nemotron-3-ultra-550b-a55b; advice only)

**Status Report — GitHub Actions Problems**

---

### 1. `plan21.yml` — stale (no run for 44.9 h, schedule allows 30 h)
**Likely cause:** The scheduled trigger didn’t fire. Common reasons: GitHub’s scheduler can drift, the workflow file may have a syntax error in the `on.schedule` cron, or the workflow was disabled/renamed.  
**Next step:** Open the workflow file and verify the `on.schedule` cron expression is valid and the workflow is enabled. Then manually trigger a run (Actions → plan21 → Run workflow) to confirm it executes.

---

### 2. `plan23.yml` — stale (no run for 3.9 h, schedule allows 3 h)
**Likely cause:** Same class of issue as plan21 — scheduler drift, cron syntax, or workflow disabled. The shorter interval makes drift more noticeable.  
**Next step:** Check the cron expression in `plan23.yml` and ensure the workflow is enabled. Manually trigger a run to verify it works.

---

### 3. `plan24.yml` — failed (latest run)
**Likely cause:** Two errors in the log:
1. **Artifact upload failed:** `Invalid pattern '/home/runner/work/tradebot/tradebot/../plan24_store'. Relative pathing '.' and '..' is not allowed.` — the `path` input for `actions/upload-artifact` uses `..`, which GitHub Actions rejects.
2. **Git push initially rejected** (remote had new commits), but the rebase+retry succeeded (`826173c..0c028b5  HEAD -> main`). The job still failed because the upload-artifact step errored.

**Next step:** In `plan24.yml`, change the `path` for `actions/upload-artifact` to an absolute path without `..` (e.g., `${{ github.workspace }}/../plan24_store` won’t work; use a path inside the workspace or set `working-directory` so the relative path resolves cleanly). Re-run the workflow after the fix.

---

**Note:** I cannot see your local PC. If the stale workflows are also triggered by a local script or machine that’s offline, that would also explain the gaps.
